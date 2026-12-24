"""Tests del puente tablero ⇄ registro y de la migración por etapas (PAA2 P4-3, S-1271).

Lo que tiene que cumplirse:
- un movimiento del tablero se traduce al camino legal del ciclo, en orden y con quién lo hizo
  (Traduccion*); Empezar desde el navegador es la aprobación «sin firma»;
- Terminada no la escribe nadie más que el validador: mover ahí lo lanza (Terminada*), y un
  agente que cierra sin Por validar es una discrepancia que devuelve la tarjeta a su sitio;
- el registro va por delante → la tarjeta se mueve sola (Proyeccion*), y la vuelta atrás
  (exportar) proyecta todo sin escribir nada en el registro;
- una etapa se supera con un ciclo limpio, una discrepancia lo reinicia y la siguiente empieza
  sola (Etapas*);
- el validador en modo tablero: commits ya en main, o cierre de Javier en el navegador si no
  hay commits (ValidadorTablero*).
"""
from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path

from org import Registro
from org import puente as pt
from org import validador as val
from org.__main__ import main

from test_validador import App, git

CENTRAL = pt.CENTRAL
CONF_ETAPAS = [{"repos": [CENTRAL]}, {"repos": ["2606-clever-cat"]}, {"repos": ["*"]}]
ESCRITORES = ["navegador", "vigia-fichas"]


def iso(segundos: float = 0) -> str:
    return (datetime.now(timezone.utc) + timedelta(seconds=segundos)).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def nota(cid, n, de, a, quien="claude", segundos=5):
    humano = quien == "javier"
    return {"id": f"{cid}-note-{n}", "at": iso(segundos), "by": quien, "kind": "transition",
            "from": de, "to": a, "text": "texto libre que no debe llegar al registro",
            "actor": {"kind": "human" if humano else "agent", "id": quien}}


def nota_m5(cid, n, de="validar", segundos=5):
    """La nota que deja `tablero/prevalidar.py cerrar` (PAA M5) al pasar una tarjeta a Terminada."""
    return {**nota(cid, n, de, "hecha", "claude", segundos),
            "text": f"{pt.INICIO_M5}: la comprobó un verificador de solo lectura…"}


def tarjeta(cid, col, app="", notas=(), commits=()):
    return {"id": cid, "col": col, "app": app, "title": "Título privado", "body": "cuerpo",
            "notes": list(notas),
            "evidence": {"commits": [{"sha": c} for c in commits]} if commits else {}}


def repo_de(card):
    return {"": CENTRAL, "Clever Cat": "2606-clever-cat"}.get(card.get("app") or "", "otro")


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.reg = Registro(self.tmp / "registro")
        pt.avanzar(self.reg, CONF_ETAPAS, ESCRITORES, {})  # etapa 1: el central

    def tearDown(self):
        self._tmp.cleanup()

    def pasada(self, *cards, exportar=False):
        plan = pt.planear(self.reg, {"cards": list(cards)}, repo_de,
                          pt.repos_gestionados(self.reg), exportar=exportar)
        etapa = next((e for e in pt.etapas(self.reg) if e["estado"] == "en_ciclo"), None)
        res = pt.aplicar(self.reg, plan, etapa)
        self.assertEqual(res["rechazados"], [], res)
        return plan

    def estado(self, cid):
        return (self.reg.ver("tarea", cid) or {}).get("estado")

    def tipos(self, cid):
        return [h["tipo"] for h in self.reg.ver("tarea", cid)["historial"]]


class Caminos(unittest.TestCase):
    def test_caminos_mas_cortos_con_los_papeles_del_puente(self):
        self.assertEqual([p[0] for p in pt.camino("propuesta", "en_curso")],
                         ["tarea.aprobada", "tarea.lista", "tarea.asignada"])
        self.assertEqual([p[0] for p in pt.camino("entregada", "en_curso")],
                         ["tarea.bloqueada", "tarea.lista", "tarea.asignada"])
        self.assertEqual(pt.camino("cerrada", "propuesta")[0][0], "tarea.reabierta")
        self.assertEqual(pt.camino("en_curso", "en_curso"), [])

    def test_cerrar_no_tiene_camino_sin_el_validador(self):
        self.assertIsNone(pt.camino("entregada", "cerrada"))
        self.assertIsNone(pt.camino("en_curso", "cerrada"))


class Traduccion(Base):
    def test_alta_de_una_tarjeta_abierta_sin_texto_libre(self):
        self.pasada(tarjeta("S-1", "validar", commits=["abc123def4567"]))
        t = self.reg.ver("tarea", "S-1")
        self.assertEqual(t["estado"], "entregada")
        self.assertEqual((t["titulo"], t["repo"], t["tipo_trabajo"]), ("S-1", CENTRAL, "tablero"))
        self.assertEqual(t["entrega"]["commits"], ["abc123def456"])
        todo = json.dumps(t, ensure_ascii=False)
        self.assertNotIn("privado", todo)
        self.assertNotIn("texto libre", todo)

    def test_empezar_desde_el_navegador_es_aprobacion_sin_firma(self):
        self.pasada(tarjeta("S-2", "propuesta"))
        self.pasada(tarjeta("S-2", "curso", notas=[
            nota("S-2", 1, "propuesta", "adelante", "javier", 5),
            nota("S-2", 2, "adelante", "curso", "claude", 6)]))
        t = self.reg.ver("tarea", "S-2")
        self.assertEqual(t["estado"], "en_curso")
        apr = [h for h in t["historial"] if h["tipo"] == "tarea.aprobada"][0]
        self.assertEqual(apr["autor"]["papel"], "planificador")
        self.assertEqual(apr["motivo"], "Javier en el tablero (sin firma)")
        self.assertEqual(t["ejecucion"]["ejecutor"], "claude")

    def test_repetir_la_pasada_no_escribe_nada(self):
        c = tarjeta("S-3", "curso")
        self.pasada(c)
        n = len([e for e in self.reg.eventos_de("tarea") if e["entidad"]["id"] == "S-3"])
        plan = self.pasada(c)
        self.assertEqual((plan["eventos"], plan["proyecciones"]), ([], []))
        self.assertEqual(len([e for e in self.reg.eventos_de("tarea") if e["entidad"]["id"] == "S-3"]), n)

    def test_pregunta_sobre_una_propuesta_no_la_aprueba(self):
        self.pasada(tarjeta("S-4", "pedida"))
        plan = self.pasada(tarjeta("S-4", "info", notas=[nota("S-4", 1, "pedida", "info")]))
        self.assertEqual(plan["eventos"], [])
        self.assertEqual(self.estado("S-4"), "propuesta")

    def test_reabrir_una_terminada(self):
        self.pasada(tarjeta("S-5", "descartada", notas=[nota("S-5", 1, "propuesta",
                                                             "descartada", segundos=-60)]))
        self.assertIsNone(self.estado("S-5"))  # cerrada antes de migrar: histórico
        self.pasada(tarjeta("S-6", "propuesta"))
        self.pasada(tarjeta("S-6", "descartada", notas=[nota("S-6", 1, "propuesta",
                                                             "descartada", "javier", 5)]))
        self.assertEqual(self.estado("S-6"), "descartada")
        self.pasada(tarjeta("S-6", "curso", notas=[nota("S-6", 1, "propuesta", "descartada",
                                                        "javier", 5),
                                                   nota("S-6", 2, "descartada", "curso",
                                                        "javier", 8)]))
        self.assertEqual(self.estado("S-6"), "en_curso")
        self.assertIn("tarea.reabierta", self.tipos("S-6"))

    def test_movimiento_que_el_puente_no_vio_lo_manda_el_tablero(self):
        self.pasada(tarjeta("S-8", "curso"))  # alta desde una copia vieja del tablero
        plan = self.pasada(tarjeta("S-8", "validar", commits=["abc"], notas=[
            nota("S-8", 1, "curso", "validar", segundos=-3600)]))  # nota anterior al alta
        self.assertEqual(plan["proyecciones"], [])
        self.assertEqual(self.estado("S-8"), "entregada")

    def test_tarjeta_que_cambia_a_un_repo_no_gestionado_retira_su_tarea(self):
        # S-1267: una tarjeta sin app recibió el repo central; luego se le puso la app de otro
        # repo. Su tarea del registro se retira (queda descartada) y no se vuelve a tocar.
        self.pasada(tarjeta("S-9", "curso"))
        self.assertEqual(self.estado("S-9"), "en_curso")
        plan = self.pasada(tarjeta("S-9", "curso", app="Roaring Lion"))
        self.assertEqual(plan["retiradas"], ["S-9"])
        self.assertEqual(self.estado("S-9"), "descartada")
        self.assertEqual(self.tipos("S-9")[-1], "tarea.retirada")
        plan = self.pasada(tarjeta("S-9", "hecha", app="Roaring Lion"))  # no se reabre ni se repite
        self.assertEqual((plan["retiradas"], plan["eventos"]), ([], []))
        self.assertEqual(self.estado("S-9"), "descartada")

    def test_tarjeta_que_pasa_a_otro_repo_gestionado_cambia_el_repo_de_su_tarea(self):
        # S-1552: tareas del laboratorio de Clever Cat nacidas con la app «Clever Cat»; al
        # ponerles «Clever Cat Lab» siguen vivas y su repo pasa a ser el del laboratorio.
        lab = {"": CENTRAL, "Clever Cat Lab": "2612-clever-cat-lab"}
        def pasada(card):
            plan = pt.planear(self.reg, {"cards": [card]}, lambda c: lab.get(c.get("app"), "app:X"),
                              {CENTRAL, "2612-clever-cat-lab"})
            self.assertEqual(pt.aplicar(self.reg, plan, None)["rechazados"], [])
            return plan
        pasada(tarjeta("S-20", "curso"))
        plan = pasada(tarjeta("S-20", "curso", app="Clever Cat Lab"))
        self.assertEqual(plan["reubicadas"], ["S-20"])
        t = self.reg.ver("tarea", "S-20")
        self.assertEqual((t["repo"], t["estado"]), ("2612-clever-cat-lab", "en_curso"))
        self.assertEqual(pasada(tarjeta("S-20", "curso", app="Clever Cat Lab"))["eventos"], [])
        # ida y vuelta: cada cambio se escribe (la clave no se repite)
        lab["Clever Cat"] = "2606-clever-cat"
        gest = {CENTRAL, "2612-clever-cat-lab", "2606-clever-cat"}
        for app, repo in [("Clever Cat", "2606-clever-cat"), ("Clever Cat Lab", "2612-clever-cat-lab"),
                          ("Clever Cat", "2606-clever-cat"), ("Clever Cat Lab", "2612-clever-cat-lab")]:
            plan = pt.planear(self.reg, {"cards": [tarjeta("S-20", "curso", app=app)]},
                              lambda c: lab.get(c.get("app"), "app:X"), gest)
            self.assertEqual(pt.aplicar(self.reg, plan, None)["rechazados"], [])
            self.assertEqual(self.reg.ver("tarea", "S-20")["repo"], repo)

    def test_no_se_reubica_a_un_repo_de_relleno_ni_con_el_validador_lanzado(self):
        def pasada(card, todo={"*"}, exportar=False):
            plan = pt.planear(self.reg, {"cards": [card]},
                              lambda c: {"": CENTRAL, "Lab": "lab"}.get(c.get("app"), "app:X"),
                              todo, exportar=exportar)
            self.assertEqual(pt.aplicar(self.reg, plan, None)["rechazados"], [])
            return plan
        pasada(tarjeta("S-21", "curso"))
        self.assertEqual(pasada(tarjeta("S-21", "curso", app="Otra"))["reubicadas"], [])
        self.assertEqual(pasada(tarjeta("S-21", "curso", app="Lab"), exportar=True)["eventos"], [])
        self.assertEqual(self.reg.ver("tarea", "S-21")["repo"], CENTRAL)
        pasada(tarjeta("S-21", "validar", commits=["abc"]))            # entregada
        self.assertEqual(pasada(tarjeta("S-21", "validar", app="Lab", commits=["abc"]))["reubicadas"], [])
        self.assertEqual(self.reg.ver("tarea", "S-21")["repo"], CENTRAL)

    def test_retirar_no_toca_ni_una_tarea_ya_cerrada_ni_la_vuelta_atras(self):
        self.pasada(tarjeta("S-10", "curso"))
        plan = self.pasada(tarjeta("S-10", "curso", app="Roaring Lion"), exportar=True)
        self.assertEqual(plan["retiradas"], [])
        self.assertEqual(self.estado("S-10"), "en_curso")

    def test_lo_que_no_esta_migrado_no_se_toca(self):
        plan = self.pasada(tarjeta("S-7", "curso", app="Clever Cat"))
        self.assertEqual(plan["eventos"], [])
        self.assertIsNone(self.estado("S-7"))


class Terminada(Base):
    def test_javier_a_terminada_lanza_el_validador_y_espera_en_por_validar(self):
        self.pasada(tarjeta("S-10", "validar", commits=["abc"]))
        plan = self.pasada(tarjeta("S-10", "hecha", notas=[
            nota("S-10", 1, "validar", "hecha", "javier")]))
        self.assertEqual(plan["despachos"], ["S-10"])
        self.assertEqual(plan["discrepancias"], [])
        self.assertEqual(plan["proyecciones"], [])  # espera en Terminada al validador
        self.assertEqual(self.estado("S-10"), "entregada")
        again = self.pasada(tarjeta("S-10", "hecha", notas=[
            nota("S-10", 1, "validar", "hecha", "javier")]))
        self.assertEqual((again["eventos"], again["despachos"]), ([], ["S-10"]))  # se relanza

    def test_si_el_validador_devuelve_vuelve_a_en_curso(self):
        self.pasada(tarjeta("S-13", "validar", commits=["abc"]))
        c = tarjeta("S-13", "hecha", notas=[nota("S-13", 1, "validar", "hecha", "javier")])
        self.pasada(c)
        self.reg.escribir("tarea.devuelta", ("tarea", "S-13"), "validador", "validador-prueba",
                          "S-13:dev", {"motivo": "falta fusionarlo"},
                          ahora=datetime.now(timezone.utc) + timedelta(seconds=30))
        plan = self.pasada(c)
        self.assertEqual(plan["despachos"], [])
        self.assertEqual(plan["proyecciones"][0]["a"], "curso")
        self.assertIn("falta fusionarlo", plan["proyecciones"][0]["nota"])

    def test_javier_cierra_desde_en_curso_pasa_por_entregada(self):
        self.pasada(tarjeta("S-11", "curso"))
        plan = self.pasada(tarjeta("S-11", "hecha", notas=[
            nota("S-11", 1, "curso", "hecha", "javier")]))
        self.assertEqual(plan["despachos"], ["S-11"])
        self.assertEqual(self.estado("S-11"), "entregada")

    def test_un_agente_que_cierra_sin_validar_es_discrepancia(self):
        self.pasada(tarjeta("S-12", "curso"))
        plan = self.pasada(tarjeta("S-12", "hecha", notas=[
            nota("S-12", 1, "curso", "hecha", "claude")]))
        self.assertEqual(plan["despachos"], [])
        self.assertEqual(plan["discrepancias"][0]["clase"], "terminada sin pasar por Por validar")
        self.assertEqual(plan["proyecciones"][0]["a"], "curso")
        self.assertEqual(self.estado("S-12"), "en_curso")
        etapa = pt.etapas(self.reg)[0]
        self.assertEqual(len(etapa["discrepancias"]), 1)
        self.assertEqual(etapa["discrepancias"][0]["tarjeta"], "S-12")

    def test_un_movimiento_rechazado_no_frena_los_siguientes(self):
        """S-1676: el cierre rechazado se anota una vez y lo que viene detrás se procesa."""
        self.pasada(tarjeta("S-13", "curso"))
        mal = nota("S-13", 1, "curso", "hecha", "claude", segundos=5)
        self.pasada(tarjeta("S-13", "hecha", notas=[mal]))
        plan = self.pasada(tarjeta("S-13", "curso", notas=[mal]))
        self.assertEqual(plan["discrepancias"], [])  # no se vuelve a anotar
        plan = self.pasada(tarjeta("S-13", "validar", commits=["abc"], notas=[
            mal, nota("S-13", 2, "curso", "validar", "claude", segundos=10)]))
        self.assertEqual(plan["discrepancias"], [])
        self.assertEqual(self.estado("S-13"), "entregada")
        etapa = pt.etapas(self.reg)[0]
        self.assertEqual([d["movimiento"] for d in etapa["discrepancias"]], ["S-13-note-1"])

    def test_discrepancia_antigua_sin_id_casa_por_columnas_autor_y_fecha(self):
        m = {"id": "x", "de": "info", "a": "hecha", "actor": "claude",
             "fecha": pt._fecha("2026-12-14T10:00:00Z")}
        d = {"tarjeta": "S-1", "de": "info", "a": "hecha", "escritor": "claude",
             "fecha": "2026-12-16T16:54:39.748801Z"}
        self.assertTrue(pt._ya_rechazado(m, [d]))
        self.assertFalse(pt._ya_rechazado({**m, "fecha": pt._fecha("2026-12-20T10:00:00Z")}, [d]))
        self.assertFalse(pt._ya_rechazado({**m, "de": "validar"}, [d]))
        self.assertFalse(pt._ya_rechazado(m, [{**d, "movimiento": "otro"}]))


class Proyeccion(Base):
    def test_el_validador_cierra_y_la_tarjeta_va_a_terminada(self):
        self.pasada(tarjeta("S-20", "validar", commits=["abc"]))
        for tipo, d in (("tarea.verificada", {}), ("tarea.integrada", {}),
                        ("tarea.cerrada", {})):
            self.reg.escribir(tipo, ("tarea", "S-20"), "validador", "validador-prueba",
                              f"S-20:{tipo}", d)
        plan = self.pasada(tarjeta("S-20", "validar", commits=["abc"]))
        self.assertEqual(plan["eventos"], [])
        self.assertEqual((plan["proyecciones"][0]["a"], plan["proyecciones"][0]["nota"]),
                         ("hecha", "Cerrada por el validador (el registro manda)."))

    def test_vuelta_atras_proyecta_todo_sin_escribir(self):
        self.pasada(tarjeta("S-21", "curso"), tarjeta("S-22", "validar"))
        n = len(list((self.tmp / "registro" / "eventos").rglob("*.json")))
        plan = pt.planear(self.reg, {"cards": [
            tarjeta("S-21", "propuesta", notas=[nota("S-21", 1, "curso", "propuesta")]),
            tarjeta("S-22", "validar"), tarjeta("S-23", "curso")]}, repo_de,
            pt.repos_gestionados(self.reg), exportar=True)
        self.assertEqual(plan["eventos"], [])
        self.assertEqual([(p["tarjeta"], p["a"]) for p in plan["proyecciones"]],
                         [("S-21", "curso")])
        self.assertEqual(len(list((self.tmp / "registro" / "eventos").rglob("*.json"))), n)


class Etapas(Base):
    def test_ciclo_limpio_supera_la_etapa_y_empieza_la_siguiente(self):
        r = pt.avanzar(self.reg, CONF_ETAPAS, ESCRITORES, {"navegador": [iso(5)]})
        self.assertEqual((r["estado"], r["ciclo"]["faltan"]), ("en_ciclo", ["vigia-fichas"]))
        r = pt.avanzar(self.reg, CONF_ETAPAS, ESCRITORES,
                       {"navegador": [iso(5)], "vigia-fichas": [iso(6)]})
        self.assertEqual((r["estado"], r["siguiente"]), ("superada", 2))
        self.assertEqual(pt.repos_gestionados(self.reg), {CENTRAL, "2606-clever-cat"})

    def test_una_discrepancia_reinicia_el_ciclo(self):
        self.pasada(tarjeta("S-30", "curso"))
        self.pasada(tarjeta("S-30", "hecha", notas=[nota("S-30", 1, "curso", "hecha")]))
        disc = pt.etapas(self.reg)[0]["discrepancias"][0]["fecha"]
        r = pt.avanzar(self.reg, CONF_ETAPAS, ESCRITORES,
                       {"navegador": [iso(-60)], "vigia-fichas": [iso(-60)]})
        self.assertEqual(r["estado"], "en_ciclo")
        self.assertEqual(r["ciclo"]["desde"], disc)  # el ciclo cuenta desde la discrepancia
        self.assertEqual(sorted(r["ciclo"]["faltan"]), ESCRITORES)

    def test_tras_la_ultima_etapa_termina_y_revertir_apaga(self):
        for _ in range(3):
            pt.avanzar(self.reg, CONF_ETAPAS, ESCRITORES,
                       {e: [iso(30)] for e in ESCRITORES})
        self.assertEqual(pt.avanzar(self.reg, CONF_ETAPAS, ESCRITORES, {})["estado"],
                         "terminada")
        self.reg.escribir("migracion.revertida", ("migracion", "tablero-3"), "planificador",
                          "p", "rev", {"motivo": "prueba"})
        self.assertEqual(pt.avanzar(self.reg, CONF_ETAPAS, ESCRITORES, {})["estado"],
                         "revertida")
        self.assertNotIn("*", pt.repos_gestionados(self.reg))


class Orden(unittest.TestCase):
    def test_org_puente_de_principio_a_fin(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "central" / "tablero").mkdir(parents=True)
            board = d / "central" / "tablero" / "board.json"
            conf = d / "central" / "tablero" / "migracion.json"
            board.write_text(json.dumps({"cards": [tarjeta("S-40", "curso"),
                                                   tarjeta("S-41", "curso", app="X Y")]}),
                             encoding="utf-8")
            conf.write_text(json.dumps({"activa": True, "etapas": CONF_ETAPAS,
                                        "escritores": {e: {} for e in ESCRITORES}}),
                            encoding="utf-8")
            base = ["--raiz", str(d / "registro"), "puente", "--tablero", str(board),
                    "--config", str(conf), "--sin-subir"]
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(base + ["--ensayo"]), 0)
            self.assertEqual(json.loads(out.getvalue())["plan"]["eventos"], [])  # sin etapa
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(base), 0)
            r = json.loads(out.getvalue())
            self.assertEqual(r["inicio"]["estado"], "iniciada")
            self.assertEqual(r["plan"]["creadas"], ["S-40"])
            self.assertEqual(Registro(d / "registro").ver("tarea", "S-40")["estado"], "en_curso")


class Resolver(unittest.TestCase):
    def test_app_sin_repo_en_el_manifest_usa_su_carpeta(self):
        # S-1552: el manifest ya no da el repo de ninguna app (notes_url apunta a la web).
        with tempfile.TemporaryDirectory() as d:
            raiz = Path(d)
            for n in ("2606-sharp-crab", "2606-sharp-crab-s1565", "tsp-license-server",
                      "2606-clever-cat", "2612-clever-cat-lab", "2606-dos", "2607-dos"):
                (raiz / n / ".git").mkdir(parents=True)
            (raiz / "2611-sin-git").mkdir()
            manifest = {"tools": [{"tool": "sharp-crab", "display_name": "Sharp Crab JSON Viewer",
                                   "notes_url": "https://thestromboliproject.com/guides/sharp-crab/"}]}
            repo_de = pt.resolver({"": CENTRAL, "Site": CENTRAL}, manifest, raiz=raiz)
            casos = {"Sharp Crab": "2606-sharp-crab", "License Server": "tsp-license-server",
                     "Clever Cat": "2606-clever-cat", "Site": CENTRAL, "": CENTRAL,
                     "Palantir": "app:Palantir", "Dos": "app:Dos", "Sin Git": "app:Sin Git"}
            for app, repo in casos.items():
                self.assertEqual(repo_de({"app": app}), repo, app)
            self.assertEqual(repo_de({}), CENTRAL)
            self.assertEqual(pt.resolver({})({"app": "Sharp Crab"}), "app:Sharp Crab")  # sin raíz


class ValidadorTablero(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.reg = Registro(self.tmp / "registro")
        self.app = App(self.tmp / "central")
        git(self.app.dir, "checkout", "-q", "main")

    def tearDown(self):
        self._tmp.cleanup()

    def entregar(self, commits=(), repo=CENTRAL):
        T = ("tarea", "S-50")
        for tipo, papel, datos in [
                ("tarea.propuesta", "direccion",
                 {"titulo": "S-50", "repo": repo, "tipo_trabajo": "tablero"}),
                ("tarea.aprobada", "planificador", {}), ("tarea.lista", "planificador", {}),
                ("tarea.asignada", "planificador", {"ejecutor": "claude"}),
                ("tarea.entregada", "trabajador",
                 {"resumen": "S-50 a Por validar",
                  **({"commits": list(commits)} if commits else {})})]:
            self.reg.escribir(tipo, T, papel, pt.IDENTIDAD, f"S-50:{tipo}", datos)

    def validar(self, **kw):
        kw.setdefault("fuente", str(self.app.dir))
        return val.validar(self.reg, "S-50", "validador-prueba",
                           evidencias=self.tmp / "ev", subir=False, **kw)

    def test_tarjeta_de_app_con_commit_en_el_central_se_verifica(self):
        # S-1571: guía de Sharp Crab en la web; el commit está en el central, no en la app.
        crab = App(self.tmp / "crab")
        git(crab.dir, "checkout", "-q", "main")
        self.app.poner({"site/guides/crab.html": "linux\n"})
        c = self.app.commit("guía")
        self.entregar([c[:12]], repo="2606-sharp-crab")
        r = self.validar(fuente=str(crab.dir), fuente_central=str(self.app.dir))
        self.assertEqual(r["veredicto"], "verificada", r)
        self.assertIn("repo central", " ".join(x.get("detalle") or "" for x in r["comprobaciones"]))

    def test_commit_del_central_sin_fusionar_se_devuelve(self):
        crab = App(self.tmp / "crab")
        git(crab.dir, "checkout", "-q", "main")
        git(self.app.dir, "checkout", "-q", "trabajo")
        self.app.poner({"site/guides/crab.html": "a medias\n"})
        c = self.app.commit("sin fusionar")
        git(self.app.dir, "checkout", "-q", "main")
        self.entregar([c], repo="2606-sharp-crab")
        r = self.validar(fuente=str(crab.dir), fuente_central=str(self.app.dir))
        self.assertEqual(r["veredicto"], "devuelta", r)
        self.assertIn("repo central", r["motivo"])

    def test_sin_copia_del_central_se_juzga_sin_el_y_queda_dicho(self):
        crab = App(self.tmp / "crab")
        git(crab.dir, "checkout", "-q", "main")
        crab.poner({"doc.md": "hecho\n"})
        c = crab.commit("trabajo fusionado")
        self.entregar([c[:12]], repo="2606-sharp-crab")
        r = self.validar(fuente=str(crab.dir), fuente_central=str(self.tmp / "no-existe"))
        self.assertEqual(r["veredicto"], "verificada", r)
        self.assertIn("no pude copiar el repo central", " ".join(r["no_verificado"]))
        self.assertEqual(val.repo_de_copia({}), "")
        self.assertEqual(val.repo_de_copia({"repo": None}), "")

    def test_repo_de_relleno_app_se_juzga_contra_el_central(self):
        # «app:<Nombre>»: tareas creadas antes de que el puente resolviera las apps.
        self.app.poner({"doc.md": "hecho\n"})
        c = self.app.commit("trabajo fusionado")
        self.entregar([c[:12]], repo="app:Sharp Crab")
        self.assertEqual(val.repo_de_copia(self.reg.ver("tarea", "S-50")), CENTRAL)
        r = self.validar()
        self.assertEqual(r["veredicto"], "verificada", r)

    def test_commits_ya_en_main_se_verifican_integran_y_cierran(self):
        self.app.poner({"doc.md": "hecho\n"})
        c = self.app.commit("trabajo fusionado")
        self.entregar([c[:12]])
        r = self.validar()
        self.assertEqual(r["veredicto"], "verificada", r["fallos"])
        self.assertEqual(r["politica"], "validador/tablero@1")
        t = self.reg.ver("tarea", "S-50")
        self.assertEqual(t["estado"], "cerrada")
        self.assertIn("pruebas", " ".join(t["veredicto"].get("no_verificado", [])))

    def test_commit_sin_fusionar_se_devuelve(self):
        git(self.app.dir, "checkout", "-q", "trabajo")
        self.app.poner({"doc.md": "a medias\n"})
        c = self.app.commit("sin fusionar")
        git(self.app.dir, "checkout", "-q", "main")
        self.entregar([c])
        r = self.validar()
        self.assertEqual(r["veredicto"], "devuelta")
        self.assertIn("falta fusionarlo", r["motivo"])

    def test_commit_de_otro_repo_sin_cierre_de_javier_se_bloquea(self):
        self.entregar(["3d14b7794d74"])                 # S-1267: un commit de Roaring Lion
        r = self.validar()
        self.assertEqual(r["veredicto"], "bloqueada", r)
        self.assertIn("con commits de otro repo", r["bloqueo"])

    def test_commit_de_otro_repo_cerrado_por_javier_se_verifica(self):
        self.entregar(["3d14b7794d74"])
        self.app.poner({"tablero/board.json": json.dumps({"events": [
            {"type": "card.transition", "cardId": "S-50", "summary": "validar -> hecha",
             "actor": {"kind": "human", "id": "javier"}, "at": iso(5)}]})})
        self.app.commit("tablero")
        r = self.validar()
        self.assertEqual(r["veredicto"], "verificada", r)
        self.assertIn("otro repo", " ".join(self.reg.ver("tarea", "S-50")["veredicto"]["no_verificado"]))

    def test_repo_con_releases_vale_el_commit_en_su_rama(self):
        git(self.app.dir, "tag", "v1.0.0")
        git(self.app.dir, "checkout", "-q", "trabajo")
        self.app.poner({"doc.md": "terminado, espera a la release\n"})
        c = self.app.commit("Rama: terminada")
        git(self.app.dir, "checkout", "-q", "main")
        self.entregar([c])
        r = self.validar()
        self.assertEqual(r["veredicto"], "verificada", r["fallos"])
        self.assertIn("próxima", " ".join(self.reg.ver("tarea", "S-50")["veredicto"]["no_verificado"]))

    def test_sin_commits_vale_el_cierre_de_javier_en_el_navegador(self):
        self.entregar()
        self.app.poner({"tablero/board.json": json.dumps({"events": [
            {"type": "card.transition", "cardId": "S-50", "summary": "validar -> hecha",
             "actor": {"kind": "human", "id": "javier"}, "at": iso(5)}]})})
        self.app.commit("tablero")
        r = self.validar()
        self.assertEqual(r["veredicto"], "verificada", r)
        self.assertEqual(self.reg.ver("tarea", "S-50")["estado"], "cerrada")

    def test_sin_commits_vale_el_cierre_m5_pero_queda_sin_verificar(self):
        # S-1552: nada que comprobar y la cerró el cerrador M5: vale, y el veredicto lo dice.
        self.entregar()
        self.app.poner({"tablero/board.json": json.dumps({
            "events": [{"type": "card.transition", "cardId": "S-50", "summary": "validar -> hecha",
                        "actor": {"kind": "agent", "id": "claude"}, "at": iso(5)}],
            "cards": [{"id": "S-50", "notes": [nota_m5("S-50", 1)]}]})})
        self.app.commit("tablero")
        r = self.validar()
        self.assertEqual(r["veredicto"], "verificada", r)
        nv = " ".join(self.reg.ver("tarea", "S-50")["veredicto"]["no_verificado"])
        self.assertIn("orden permanente M5", nv)

    def test_commit_de_otro_repo_vale_el_cierre_m5_sin_verificar(self):
        self.entregar(["3d14b7794d74"])
        self.app.poner({"tablero/board.json": json.dumps({
            "cards": [{"id": "S-50", "notes": [nota_m5("S-50", 1)]}]})})
        self.app.commit("tablero")
        r = self.validar()
        self.assertEqual(r["veredicto"], "verificada", r)
        nv = " ".join(self.reg.ver("tarea", "S-50")["veredicto"]["no_verificado"])
        self.assertIn("otro repo", nv)
        self.assertIn("orden permanente M5", nv)

    def test_cierre_del_triaje_vale_sin_verificar(self):
        # T-2026-12-24-10: el triaje de Por validar (S-1678) cierra con su orden literal; antes
        # se bloqueaba y la tarjeta volvía a Pendiente, con un correo rojo por cada una.
        for orden in pt.ORDENES_TRIAJE:
            with self.subTest(orden=orden[:30]):
                self.tearDown()
                self.setUp()
                self.entregar()
                n = {**nota_m5("S-50", 1),
                     "text": f"{pt.NOTA_M5}: «{orden}»"}
                self.app.poner({"tablero/board.json": json.dumps({
                    "cards": [{"id": "S-50", "notes": [n]}]})})
                self.app.commit("tablero")
                r = self.validar()
                self.assertEqual(r["veredicto"], "verificada", r)
                nv = " ".join(self.reg.ver("tarea", "S-50")["veredicto"]["no_verificado"])
                self.assertIn("triaje de Por validar", nv)

    def test_cierre_con_una_orden_cualquiera_sigue_sin_valer(self):
        self.entregar()
        n = {**nota_m5("S-50", 1),
             "text": f"{pt.NOTA_M5}: «cierra la tarjeta»"}  # orden suelta, no del cerrador
        self.app.poner({"tablero/board.json": json.dumps({
            "cards": [{"id": "S-50", "notes": [n]}]})})
        self.app.commit("tablero")
        self.assertEqual(self.validar()["veredicto"], "bloqueada")

    def test_cierre_m5_que_no_vale(self):
        falsa = {**nota_m5("S-50", 1), "text": f"{pt.NOTA_M5}: «x»\n\n{pt.MARCA_M5}"}
        for n in (nota_m5("S-50", 1, de="curso"),         # no sale de Por validar
                  nota_m5("S-50", 1, segundos=-3600),     # anterior a la entrega
                  falsa):                                  # sin la orden literal del cerrador
            with self.subTest(n=n["text"][:40]):
                self.tearDown()
                self.setUp()
                self.entregar()
                self.app.poner({"tablero/board.json": json.dumps({
                    "cards": [{"id": "S-50", "notes": [n]}]})})
                self.app.commit("tablero")
                self.assertEqual(self.validar()["veredicto"], "bloqueada")

    def test_commit_que_no_esta_en_el_repo_no_lo_tapa_el_cierre_m5(self):
        # Con commits propios sin fusionar, el cierre M5 no cuenta: es un fallo comprobable.
        git(self.app.dir, "checkout", "-q", "trabajo")
        self.app.poner({"doc.md": "sin fusionar\n"})
        c = self.app.commit("a medias")
        git(self.app.dir, "checkout", "-q", "main")
        self.app.poner({"tablero/board.json": json.dumps({
            "cards": [{"id": "S-50", "notes": [nota_m5("S-50", 1)]}]})})
        self.app.commit("tablero")
        self.entregar([c])
        r = self.validar()
        self.assertEqual(r["veredicto"], "devuelta", r)

    def test_sin_commits_ni_cierre_de_javier_se_bloquea(self):
        self.entregar()
        self.app.poner({"tablero/board.json": json.dumps({"events": [
            {"type": "card.transition", "cardId": "S-50", "summary": "validar -> hecha",
             "actor": {"kind": "agent", "id": "claude"}, "at": iso(5)}]})})
        self.app.commit("tablero")
        r = self.validar()
        self.assertEqual(r["veredicto"], "bloqueada")
        self.assertEqual(self.reg.ver("tarea", "S-50")["estado"], "bloqueada")


if __name__ == "__main__":
    unittest.main()
