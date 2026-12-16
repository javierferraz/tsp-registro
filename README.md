# tsp-registro

Registro central de The Stromboli Project (PAA2, fase 2, tarjeta S-1264). **En observación: aún no
sustituye nada** (ni el tablero ni las carpetas de tarea de Lion).

Diseño: `2606-thestromboliproject/docs/organizacion/02-arquitectura.md` §3, §3.1 bis, §3.1 ter,
§3.3 y §9 bis.

## Cómo funciona

- **Un fichero por evento** en `eventos/AAAA/MM/DD/AAAAMMDDTHHMMSSZ-<id>.json`. Solo se añade; un
  evento nunca se edita ni se borra.
- **`org` es el único escritor.** Valida cabecera, versión de esquema, papel del autor y transición
  antes de escribir. Un fichero que no pase (por ejemplo, escrito a mano) queda en `rechazados` y no
  cuenta para el estado.
- **Estado calculado** en `estado/` (un JSON por tipo de entidad, `rechazados.json`, `resumen.json`)
  e **índice SQLite** en `.indice/`. Los dos son desechables y están fuera de git: se borran y se
  recalculan desde `eventos/` (`org recalcular`).
- **Sin dependencias:** Python 3.10+ y biblioteca estándar.

## Uso

```
py -m org tipos [--papel trabajador]          # qué eventos hay y quién puede escribirlos
py -m org escribir tarea.propuesta tarea:T-0001 --clave T-0001:propuesta --papel direccion --identidad claude-S-1264 --datos "{\"titulo\": \"...\", \"repo\": \"...\"}"
py -m org ver tarea:T-0001                    # estado calculado de una entidad
py -m org estado                              # pone al día el índice y escribe estado/
py -m org recalcular                          # borra índice y estado/ y los recalcula
py -m org rechazados                          # eventos en disco que no pasan
py -m org subir                               # commit de los eventos nuevos y push
```

- `--datos` admite JSON, `@fichero.json` o `-` (entrada estándar).
- Papel e identidad: `--papel`/`--identidad` o `ORG_PAPEL`/`ORG_IDENTIDAD`. Raíz: `--raiz` u
  `ORG_RAIZ` (por defecto, este repo).
- Salida: 0 aceptado (o repetido sin cambios: `"nuevo": false`), 1 rechazado, 2 error.

## Importador y comparación diaria (S-1265)

El registro copia lo que dicen las fuentes de hoy, **sin cambiarlas ni sustituirlas**: el tablero
sigue mandando.

```
py -m org diario                  # importar + comparar + cartera; deja informes/AAAA-MM-DD.md y .json y sube
py -m org importar                # solo copiar en el registro lo que ha cambiado
py -m org comparar [--md] [--desde AAAA-MM-DD]   # registro frente a tablero, sin escribir nada
py -m org cartera                 # cartera desde el manifest frente a las cuatro listas
```

- **Fuentes, todas solo lectura:** `tablero/board.json` del disco del repo central (es el fichero
  vivo); las carpetas de tarea de Roaring Lion (`%LOCALAPPDATA%\RoaringLion\tasks`); y, desde
  `origin/main` del repo central tras un `git fetch`, los informes de los vigías, el manifest y las
  cuatro listas (la copia local puede ir atrasada, 01 a4). El `fetch` solo pone al día las
  referencias remotas del central: no toca su carpeta de trabajo ni sus ramas. Opciones: `--central`, `--lion`, `--ref`,
  `--sin-fetch`, `--sin-subir`, `--fecha`.
- **Qué compara:** fidelidad (registro ↔ tablero y Lion, campo a campo), anomalías de la historia
  (saltos fuera del ciclo de 02 §3.3, revisiones que bajan, cambios de columna sin nota, tarjetas
  que desaparecen), tareas de Lion que no casan con la columna de su tarjeta y vigías sin informe
  nuevo a tiempo. Más la cartera del manifest frente a `catalog.js`, `catalogo-apps.json`,
  `app-matrix.md` y `CONTEXT.md` §8.
- **Tarea programada** `TSP registro diario` (cada día a las 07:15, y al encender si se pasó):
  `wscript.exe ejecutar-oculto.vbs py -m org diario`, sin ventana. Registro de pasadas en
  `.indice/diario.log`.
- **Privacidad:** nunca entran títulos, cuerpos, notas, prompts ni correos. De una tarjeta, solo
  columna, fechas, revisión, etiquetas, app, número de notas, commits y una huella del texto (16
  caracteres de un sha256) que dice *que* cambió, no *qué*. Del soporte, solo cuántos correos.

## El parte diario (S-1266, PAA2 P3-1)

Una sola página HTML generada del registro: `estado/parte.html` (fuera de git; se rehace cada
mañana al final de `org diario`, o a mano con `py -m org parte`). Se abre en Helios. **Corre al
lado del parte de Telegram, que no cambia**, hasta que Javier prefiera uno de los dos.

- **Orden (06 §5.1):** lo que le toca a Javier arriba (preguntas en «Pendiente», tarjetas de «Por
  validar» con comprobación *decisión*, tareas de Lion paradas), y luego problemas, hecho en las
  últimas 24 h, en marcha, sin verificar, negocio y gasto.
- **Dice lo que no sabe:** registro sin informe de hoy, vigía con «sin cambios» falso, muestra
  pequeña, ventas y coste sin dato. Si una sección está vacía, lo dice en una línea.
- **Tope:** 5 filas por sección y 8 identificadores por fila agrupada; el resto se cuenta.
- **Sin títulos ni rutas:** el registro no los guarda (D-8). Cada tarjeta enlaza al tablero
  local, donde está el detalle; las tareas de Lion salen con su id y su repo, sin enlace.
- Solo lee: no escribe eventos. Si falla, `org diario` sigue y lo apunta en su línea del log.

| N.º | Decisión (S-1266) | Descartada | Por qué |
|---|---|---|---|
| D-17 | Sin títulos de tarjeta: id con enlace al tablero, app y antigüedad | Leer los títulos del tablero al generar | Pueden llevar nombres o textos de clientes (D-8 y prompt P3-1: sin datos personales) |
| D-18 | «Por validar» con *ojos* o *máquina* va a «Sin verificar», no arriba | Todo «Por validar» arriba | Esas las puede cerrar otro verificador (PAA M5); arriba solo lo que solo decide Javier |
| D-19 | Ventana fija de 24 h | «Desde tu última visita» | El parte no sabe cuándo lo abrió Javier; queda para la puerta (P3-2) |
| D-20 | `estado/parte.html`, fuera de git | `informes/` en git | Se regenera entero cada día; en git solo sumaría ruido |

## Botones de Telegram que deciden (S-1268, PAA2 P3-3)

Un botón de TSPBot que se pulsa acaba como evento del registro. **Lista cerrada, sin texto
libre:** pausar (`p:suave|dura|emergencia`), reanudar (`r`), aprobar o rechazar una tarea
propuesta (`a:<id>`, `x:<id>`) y ver su detalle (`d:<id>`). **Nada publica**: publicar una tanda
sigue pidiendo la sesión de GitHub de Javier.

```
Telegram ──POST──▶ Worker de Cloudflare ──repository_dispatch──▶ workflow telegram.yml ──▶ org telegram ──▶ evento + aviso
               (secreto, quién pulsa, lista)                       (vuelve a validar la acción)
```

- **Worker** (`telegram/worker.mjs`): sin estado. Si el secreto del webhook no es el nuestro,
  responde 401; si quien pulsa no es `JAVIER_ID`, «No autorizado.»; si la acción no es de la lista,
  «Acción no válida.». En los tres casos no sale nada hacia GitHub. Contesta a Telegram en el
  cuerpo del webhook, así que no lleva el token del bot.
- **Workflow** (`.github/workflows/telegram.yml`): `org telegram --accion … --pulsacion …
  --subir --enviar`, que escribe con papel `javier` e identidad `telegram`, sube y solo entonces
  avisa (si algo falla, avisa «No se registró»). Sin grupo de concurrencia, para que GitHub no
  cancele pulsaciones seguidas. A mano
  (`workflow_dispatch`) manda el panel: estado de la pausa y su botón.
- **Pausa:** cada una es una entidad `pausa:tg-<pulsación>` (`pausa.activada` → `activa`,
  `pausa.retirada` → `retirada`). Hay pausa mientras quede alguna activa; reanudar las retira
  todas. **Todavía nadie la respeta**: el planificador, los workflows y los hooks la leerán en P5-2.
- Pruebas: `py -m unittest discover -s tests` y `node --test telegram/`.

**Coste comprobado (2026-11-23):** Workers Free, 0 $, 100 000 peticiones al día y 10 ms de CPU
por petición; al pasarse, error 1027, no cobro (páginas oficiales *pricing*, *limits* y
*plans* de Cloudflare). No consta si el alta pide tarjeta. Cada pulsación gasta además un
minuto de Actions de este repo privado (cupo mensual del plan de GitHub; no lo he comprobado).

**Para encenderlo (lo hace Javier: credenciales y cuenta suyas):**

1. Cuenta gratuita de Cloudflare y `npx wrangler login`.
2. Token fino de GitHub solo para `javierferraz/tsp-registro`, permiso *Contents: read and
   write* (el que pide `repository_dispatch` a un token fino, según la tabla de permisos; no
   verificado).
3. Desde `telegram/`: `npx wrangler deploy`, luego `npx wrangler secret put GITHUB_TOKEN` y
   `npx wrangler secret put JAVIER_ID` (su id de usuario de Telegram, no el del canal).
4. `py telegram/conectar_webhook.py <url del Worker>`: genera el secreto, lo guarda en el
   Worker y conecta TSPBot sin mostrarlo. `--quitar` lo desconecta.
5. Secretos `TSPBOT_TOKEN` y `TSPBOT_CHAT_ID` en este repo para los avisos de vuelta.
6. Lanzar el workflow a mano: llega el panel con «⏸ Pausar».

| N.º | Decisión (S-1268) | Descartada | Por qué |
|---|---|---|---|
| D-21 | Cloudflare Worker de intermediario | Cron de GitHub leyendo `getUpdates` | Sin servidor, pero con retrasos de cron y minutos gastados aunque no se pulse nada (a6 §9) |
| D-22 | La identidad se comprueba en el Worker; el workflow solo revalida la acción | Repetir el id de Javier en GitHub | Solo el Worker ve la pulsación; a `repository_dispatch` solo llega quien tiene token de escritura |
| D-23 | Una entidad por pausa | Una entidad `pausa:general` que se activa y retira | Un tipo que crea solo vale una vez (`desde` = nada); así no se toca el motor de estados y cada pausa queda con su historia |
| D-24 | Aprobar y rechazar = `tarea.aprobada` / `tarea.descartada` | Un tipo nuevo de «decisión por botón» | Son las transiciones que ya tiene el papel javier; el ciclo se valida igual |
| D-25 | Los intentos ajenos no se registran: solo una línea con el motivo en el log del Worker | Evento por intento rechazado | Un desconocido podría llenar el registro a pulsaciones |
| D-26 | El panel solo ofrece pausa suave y reanudar | Botón de emergencia | Ningún nivel tiene efecto hasta P5-2; un botón de «emergencia» prometería lo que no hace |

## Contrato de trabajo ampliado y reserva de recursos (S-1269, PAA2 P4-1)

Diseño: `02-arquitectura.md` §4, §5.1, §8.3 y §9 ter. **Aún no sustituye al tablero** ni a las
carpetas de tarea de Lion: son las piezas que usarán el planificador (P5-1) y el validador (P4-2).

```
py -m org latido T-1 --identidad w1 [--ficheros a.py b.py]     # agrupado; sube si escribe
py -m org punto-control T-1 --identidad w1 --hecho "…" --sigue "…" [--ficheros …] [--a-medias …] [--rama s1] [--commit abc]
py -m org caducar --identidad plan [--minutos 20]               # el planificador
py -m org contrato T-1                                          # lo que recibe el trabajador
py -m org reservar manifest --identidad w1 [--minutos 30] [--tarea T-1]   # 0 = tuya, 3 = no
py -m org liberar R-… --identidad w1  ·  py -m org renovar R-… --identidad w1 --minutos 30
py -m org recursos  ·  py -m org volumen
```

- **Latido agrupado.** Se puede latir tan a menudo como se quiera: solo se escribe un evento si el
  último de la tarea tiene 10 min o más (12 si el día ya pasa de 500 eventos) y, al escribirse,
  se sube con todo lo pendiente. Entre medias, los ficheros tocados se acumulan en el índice local
  y salen en el siguiente latido o punto de control. Medido en los tests: 7 tareas latiendo cada
  5 min durante 14 h dejan 546 latidos (sin agrupar serían 1.176).
- **Punto de control** (v2): qué está hecho, qué sigue, ficheros tocados y a medias, rama y
  commit. Se escribe y se sube siempre.
- **Relevo.** Sin latido en 20 min, `caducar` la marca `caducada`; el planificador la devuelve a
  `lista` y la asigna a otro. `contrato` le da el último punto de control, la rama, los ficheros
  tocados y sus reservas. La ejecución anterior queda en `ejecuciones_anteriores`.
- **Informe de entrega** (`tarea.entregada` v2), sin campos libres: criterios con estado `ok`
  (con evidencia), `falla` o `no_ejecutado` (con motivo), ficheros, commits, decisiones con el
  mismo esquema que `decision.tomada` (sin clase C), lo descubierto de paso y el coste.
  `contrato` lo describe en `informe_v2`.
- **Reservas.** Una entidad `reserva` (R-…) por petición, con plazo (30 min por defecto, hasta 24 h)
  que caduca solo; se renueva mientras está viva y una caducada no se resucita. **Gana la que
  entró antes en la historia compartida**: se pide, se sube y se vuelve a leer; si hay otra viva
  delante, se escribe la retirada. Si el índice ya dice que otro la tiene, sale «ocupado» sin
  escribir nada.

| N.º | Decisión (S-1269) | Descartada | Por qué |
|---|---|---|---|
| D-27 | «La más antigua» es la que entró antes en la historia compartida (orden de los commits tras subir); la fecha solo desempata | Comparar la `fecha` del evento | Con la fecha, quien sube primero con un reloj adelantado o con su petición más tarde se cree solo y empieza; la otra llega después con fecha anterior y también gana. El test `test_gana_la_que_entra_antes…` falla con ese criterio |
| D-28 | Una entidad `reserva` por petición, con el recurso en los datos | Una entidad por recurso | El estado calculado ordena por fecha: decidiría el ganador al revés que la historia (D-27) |
| D-29 | Caducidad por plazo propio de la reserva, con `renovar` | Atarla al latido de la tarea | `ftp`, `firma` o `manifest` también se piden fuera de una tarea; renovar es raro y cuesta un evento |
| D-30 | Latido como evento cada 10 min por tarea (12 con el día por encima de 500) y subida al escribirse; el trabajador late cada 5 min o menos (`contrato` lo dice en `latir_cada_min`) | Un evento por latido y subida cada 10 min; 15 min saturado | Un latido por minuto de 5 trabajadores serían 7.200 eventos al día. Con 15 min y un trabajador que late cada 5, el latido escrito podía caer en el minuto 20, el de la caducidad (revisión en frío); con 12, como mucho en el 17. **El tope es blando**: un latido que no sale hace caducar la tarea, que es peor que pasarse; pasarse es la señal de 02 §3.1 ter (`org volumen`) |
| D-31 | v2 de latido, punto de control y entrega; la v1 sigue admitida | Ampliar la v1 | `CLAUDE.md`: nunca se cambia el significado de una versión publicada |
| D-32 | En v2, latido, punto de control y entrega solo valen del ejecutor asignado | Cualquier trabajador | Uno que vuelve tras caducar no puede pisar el relevo (02 §8.3: una sola ejecución viva) |
| D-33 | El informe usa el esquema de `decision.tomada` para sus decisiones, sin clase C | Un esquema propio | 02 §4: un solo esquema de decisiones; la C solo la escribe Javier |

Límites: la caducidad compara el plazo con el reloj de cada máquina (un desfase de minutos puede
dar por viva o caducada una reserva en el borde, y dos máquinas creerse titulares durante ese
desfase); `caducar` decide con lo que ha llegado al índice, así que un latido que no se pudo
subir no cuenta; la protección del relevo (D-32) solo cubre los eventos v2 (los trabajadores
nuevos usan v2, la v1 queda para lo ya escrito); sin red, `reservar` no confirma y se retira
(«sin_confirmar»); las reservas por máquina y pantalla dependen de que todos los procesos usen
`org`, no hay nada que impida usar el recurso sin reservarlo.

## Validador central y sello (S-1270, PAA2 P4-2)

`py -m org validar <tarea>` decide sobre una tarea entregada (informe v2) **sin fiarse del
informe**: copia limpia del repo, comprueba que los commits existen, están en la cabeza y no en la
rama principal, que los ficheros declarados son los del diff, **repite las pruebas de
`.claude/checks.json` de la rama principal** (no las de la rama entregada) sobre la cabeza y con un
entorno sin secretos, y lee cada evidencia. Una evidencia es `check:<prueba>`, `url:<https…>`,
`registro:<evento>` o la ruta de un fichero de la cabeza (con `#sha256=` opcional); el texto libre
no cuenta. Escribe `evidencia.verificada` (la salida de las pruebas, con su hash) y
`tarea.verificada` v2, `tarea.devuelta` v2 (con la lista de fallos) o `tarea.bloqueada` (sin
pruebas que repetir, tipo que aún no sabe validar —contenido, documentación— o tras 3
devoluciones). Cada veredicto lleva la política aplicada y el coste. Salida 0, 1 o 3.

- **Quien implementa no verifica:** ni el ejecutor ni quien entregó pueden escribir verificada,
  evidencia ni revisión (lo rechaza el estado, no solo el validador).
- **Interfaz, web, «publica», M y L** necesitan además una `revision.emitida` en «ok» sobre esa
  misma cabeza (`org revisar`, papel `revisor`, otra ejecución). Interfaz, también la medida visual
  del laboratorio. La web: cada URL de la tarea responde y contiene lo esperado.
- **Sello** (`org/sello.py`): con `politica/firmantes` en el registro, los eventos de validador,
  laboratorio y javier (salvo la pausa) solo cuentan si el commit que añadió su fichero está
  firmado (SSH) con la clave de ese papel. Declarar `--papel validador` o `--papel javier`, escribir
  el fichero a mano, firmar con otra clave o copiar y retocar un evento sellado lo deja en
  rechazados (clase «sello»). La clave privada va en `ORG_SELLO` y `org subir` firma. `desde <sha>`
  en ese fichero marca el corte: lo que entró antes vale sin firma.
- **En GitHub** (`.github/workflows/validador.yml`, a mano): un job sin secretos de escritura
  juzga, con las pruebas corriendo como un usuario sin privilegios que no puede tocar la decisión;
  otro job, que no ejecuta nada de la entrega, la comprueba y la registra con el sello. Sin tarea,
  hace la **autoprueba** (valida el último commit de este repo en un registro temporal) para medir.
- **Minutos:** `py -m org gasto` lee los runs del workflow y suma por job, redondeando al minuto y
  multiplicando por sistema (Linux 1, Windows 2, macOS 10), como factura GitHub.

| N.º | Decisión (S-1270) | Descartada | Por qué |
|---|---|---|---|
| D-34 | Sello por commit firmado con una clave por papel, comprobado al indexar | Fiarse del papel declarado; un token por papel | Con el papel declarado cualquiera escribe «verificada»; el token de GitHub no llega al índice de cada máquina y la firma sí (va en la historia) |
| D-35 | Se activa con `politica/firmantes`, con corte `desde <sha>` | Activarlo siempre | Sin corte, activar el sello anularía las aprobaciones ya registradas; los registros de prueba no lo necesitan |
| D-36 | Las pruebas que se repiten son las de la rama principal | Las de la rama entregada | El trabajador podría rebajarlas en su rama |
| D-37 | Juzgar y registrar en dos jobs; las pruebas, como otro usuario | Un job con la clave | El código entregado se ejecuta: con la clave en el mismo job, podría leerla o reescribir la decisión |
| D-38 | Contenido y documentación van a bloqueada | Verificarlas sin pruebas | No hay pruebas que repetir; las decide quien las pida hasta que haya un validador para ellas |
| D-39 | El coste se mide con la API de jobs (`org gasto`) y los segundos en cada veredicto | Estimarlo | La API da el inicio y fin de cada job; es lo que GitHub factura |

**Activo desde el 2026-11-23** (corte en `3b078ad`): las privadas solo están en los secretos
`ORG_SELLO_VALIDADOR` y `ORG_SELLO_JAVIER`, así que en el PC nadie escribe «verificada» ni
«aprobado»; eso sale de `validador.yml` y de los botones de Telegram. `sello.yml` (a mano) prueba
las dos claves sin escribir en el registro.

Límites: en el PC, quien edite `org` o `politica/firmantes` puede saltarse el sello (queda en la
historia); **la protección de `main` no se aplica**: GitHub crea el ruleset «main protegida» pero
no lo hace cumplir en un repo privado sin plan Team, así que un force-push podría reescribir la
historia. En local las pruebas corren como el usuario de Javier, sin aislamiento. Validar repos de
apps privados desde GitHub necesita el token de lectura `ORG_LECTOR_REPOS`.

## El registro manda: puente y migración por etapas (S-1271, PAA2 P4-3)

`org puente` (lo llama `tablero/puente.py` del repo central) hace que, en los repos migrados, el
estado de cada tarjeta lo mande el registro. El tablero sigue siendo la pantalla y guarda el texto
(D-8): la tarea del registro se llama como la tarjeta (`titulo` = `S-NNN`) y es de tipo `tablero`.

- **Tablero → registro.** Cada movimiento (nota de transición) se traduce, en orden y con quien
  lo hizo, al camino legal más corto del ciclo con los papeles planificador, dirección y
  trabajador. Empezar desde el navegador = `tarea.aprobada` del planificador «sin firma» (la
  firmada sigue siendo el botón de Telegram). Salir de Terminada o Descartada = `tarea.reabierta`.
- **Terminada la pone el validador.** Llevar a Terminada una tarea entregada (o, si es Javier,
  desde cualquier columna) lanza `validador.yml`; la tarjeta se queda en Terminada y la tarea,
  entregada, hasta el veredicto (si la devuelve o la bloquea, vuelve a su columna).
  En modo tablero (`validador/tablero@1`) el validador comprueba que los commits están en la rama
  principal (no repite las pruebas: pasaron al fusionar) o, sin commits, que Javier la pasó a
  Terminada en el navegador; si verifica, escribe también integrada y cerrada. S-1552: sin nada
  que comprobar también vale el cierre del cerrador M5 (`prevalidar.py cerrar`, por su nota), pero
  queda como no verificado en el veredicto.
- **Registro → tablero.** Si el registro va por delante (cerrada, devuelta, bloqueada), la
  tarjeta se mueve a su columna con una nota. `--exportar` aplica solo esa proyección a todo: es
  la vuelta atrás, y vale mientras dure la migración y dos semanas después de la última etapa.
- **Discrepancia** = un movimiento que el registro no acepta (un agente que cierra sin Por
  validar, una columna desconocida). La tarjeta vuelve a su sitio y se escribe
  `migracion.discrepancia` en la etapa en curso.
- **Tarjeta que cambia de repo.** Si la tarjeta pasa a un repo que el registro no gestiona (p. ej.
  se le pone la app de otro repo) y su tarea sigue abierta en el antiguo, el puente la retira con
  `tarea.retirada` (papel planificador, motivo escrito): queda `descartada` y no se vuelve a tocar.
  No sale de los caminos del puente; con `--exportar` no se escribe. Caso S-1267 (2026-11-24).
  Si pasa a otro repo que sí gestiona (p. ej. se le pone «Clever Cat Lab» a una tarea del
  laboratorio que nació con «Clever Cat»), la tarea sigue viva y cambia de repo con
  `tarea.reubicada` (papel planificador, sin cambio de estado), salvo a un «app:<Nombre>» sin
  repo resuelto. S-1552 (2026-12-16).
- **Etapas** (`migracion:tablero-N`, config en `tablero/migracion.json` del central): 1 repo
  central, 2 Clever Cat y Silent Frog, 3 el resto. Una etapa se supera (`migracion.superada`)
  con un ciclo limpio: todos los escritores de la config han escrito desde su inicio o desde la
  última discrepancia. Entonces empieza sola la siguiente. `migracion.revertida` la apaga.

## El planificador por reglas (S-1272, PAA2 P5-1)

Diseño: `02-arquitectura.md` §5, §5.0, §5.1, §5.2 y §9 ter. Programa **sin modelo** que decide qué
tarea va primero y cuáles no arrancan, siempre con el porqué. Sustituye a cerrador, arrancador e
integrador, que nadie lanzaba. **Por defecto solo mira**; no cambia nada hasta que se le pide.

```
py -m org planificar --md                                   # el plan, en español llano; no escribe
py -m org planificar --escribir [--sitio pc|github]         # caduca las que no laten y pasa a «lista»
py -m org planificar --asignar --ejecutor lion --maquina pc # reserva y asigna (pide un ejecutor real)
py -m org planificar --guardar                              # informes/planificador/AAAA-MM-DD-<sitio>.md
  opciones: --capacidad 3  --max-en-curso 8  --tope-espera 10  --sin-traer  --sin-subir
py -m org escribir tarea.valorada tarea:T-1 --papel direccion --identidad dir --clave T-1:v1 --datos @valoracion.json
```

- **Valorar (la dirección, con modelo) y ordenar (el planificador, sin modelo).** La valoración es
  un evento `tarea.valorada` con siete notas de 1 a 5, cada una con su motivo (importancia,
  urgencia, riesgo, esfuerzo, coste, probabilidad, comprobable), y opcionalmente `clase`,
  `huella`, `recursos`, `espera_javier` y `fija` (prioridad a mano, con motivo). Solo la escriben
  dirección, Javier y el motor; la última manda. Sin valoración, el planificador usa notas por
  defecto sacadas de la tarjeta del tablero (prioridad, etiquetas *fallo* y *seguridad*,
  comprobación, tamaño) y lo dice: `sin_valorar`.
- **Orden:** primero las clases que siempre pasan delante (`no_abre`, `enlace_roto`,
  `integridad`, `queja_repetida`); dentro, la prioridad fijada a mano; después **valor entre
  coste** = (importancia + urgencia + riesgo + probabilidad + comprobable) / (esfuerzo + coste);
  desempate por antigüedad. Cada puesto trae su frase del porqué.
- **Consolida** las tareas con la misma `huella` (solo la más antigua es candidata) y marca «a
  revisar» las que llevan más de 30 días en lista. Quita las que esperan una dependencia
  (de la tarea o `bloqueada_por` de su tarjeta; una desconocida frena), las que piden un recurso
  ocupado, las que tocan los mismos ficheros que otra en curso y las que alcanza una pausa
  activa (todas, si es general; S-1273).
- **No arranca lo que acabará esperando a Javier** (`espera_javier`, `publica` o tarjeta con
  comprobación *decisión*) cuando ya le esperan 10 o más (02 §5.2 y §9 ter): lo bloqueado y lo
  entregado con decisión suya. Lo demás sigue.
- **Topes medidos, no «100».** `--capacidad` la da quien llama (el PC, con su memoria y su cuota;
  02 §5.2) y `--max-en-curso` es el límite del tablero (8). No hacer nada es un resultado válido.
- **Dos sitios a la vez.** Antes de asignar, reserva `tarea:<id>` (`recursos.py`): gana la que
  entró antes en la historia compartida, la otra la deja y sigue con la siguiente; y tras ganar
  vuelve a comprobar que la tarea sigue en `lista`. La asignación lleva clave de idempotencia por
  número de intento. Tests: `DosSitios` (mismo plan viejo en los dos, ninguna tarea dos veces y
  sin rechazados) y la carrera de verdad con la fecha del perdedor anterior.
- **Dónde corre.** El comando es el mismo en los dos sitios. GitHub: `planificador.yml` (a mano y
  una vez al día, en simulación: deja el plan en `informes/planificador/`; solo asignaría
  documentación y contenido). Roaring Lion: **aún no lo llama** (hay que cambiarlo en su repo).
- **Identidad al asignar:** se añade `@<máquina>` (`--maquina`, o el nombre del equipo), para que dos planificadores con el mismo nombre en máquinas distintas no cuenten como uno. Si la subida falla tras asignar, para y devuelve `error`. Una tarea asignada a un ejecutor que no trabaja caduca a los 20 min y su tarjeta vuelve a Empezar.
- **Qué no hace:** no aprueba tarjetas (M6, sigue siendo del arrancador y de Javier), no publica,
  no valida ni cierra (eso es el validador), y no asigna a un ejecutor que no existe: sin
  trabajador que lata, la tarea caducaría a los 20 minutos.
- **Las que puso en curso el puente no caducan.** Una tarea cuya última asignación es de
  `puente-tablero` (la tarjeta está En curso) no tiene trabajador que lata; caducarla movería la
  tarjeta a Empezar. `org caducar` (P4-1) **no** tiene esa guarda: no lanzarlo a mano a todas.

| N.º | Decisión (S-1272) | Descartada | Por qué |
|---|---|---|---|
| D-34 | `tarea.valorada` como evento propio (dirección, Javier, motor), con las siete notas y su motivo | Un `tarea.propuesta` v3 con las notas | La dirección revisa la valoración después de crear la tarea (02 §5.0) y la propuesta no se puede editar |
| D-35 | Por defecto solo mira; `--escribir` y `--asignar` son explícitos | Escribir siempre | 07 §6: dos semanas decidiendo sin ejecutar; y asignar sin trabajador que lata caduca la tarea |
| D-36 | Sin valoración, notas por defecto de la tarjeta, marcadas `sin_valorar` | No ordenar lo no valorado | Hoy ninguna tarea está valorada: sin esto el plan sale vacío; y lo marcado se ve |
| D-37 | El freno por «espera a Javier» solo aplica pasado el tope (10) | Nunca arrancar lo que acabará esperándole | 02 §5.2 lo dice así; lo otro paralizaría las tareas con decisión de Javier |
| D-38 | Reservar `tarea:<id>` antes de asignar y releer el estado | Fiarse del estado tras `traer` | El estado solo ve lo ya subido: la carrera de dos planificadores sin subir necesita la reserva |
| D-39 | El planificador de GitHub solo asigna documentación y contenido | Todo tipo | Hoy no hay trabajador de GitHub; el piloto (P5-3) empieza por lo de menor riesgo |

## Motor de eventos, latidos y pausa (S-1273, PAA2 P5-2)

Diseño: `02-arquitectura.md` §8.2, §8.4, §9 y §9 ter. Todo sin modelo.

```
py -m org motor [--escribir] [--avisar]          # aplica las reglas (sin --escribir, solo dice qué haría)
py -m org motor --utilidad                       # contador por regla: disparos, tareas creadas, cuántas sirvieron
py -m org latido-proceso <nombre> --resultado ok|falla [--detalle …]
py -m org vigilar [--escribir] [--avisar] [--md] # quién falta o ha fallado (politica/procesos.json)
py -m org centinela [--avisar]                   # el segundo vigilante (PC): que el de GitHub siga latiendo
py -m org pausa estado | comprobar [--tarea T|--app A|--tipo T|--proyecto P]   # salida 0/10/11/12
py -m org pausa activar --nivel suave|dura|emergencia [--ambito app:silent-frog] --identidad … [--aplicar]
py -m org pausa retirar <id>… | --todas --identidad … [--aplicar]
py -m org pausa emergencia [--hacer]             # pone los workflows que publican de acuerdo con la pausa
```

- **Motor (`org/motor.py`).** Una tabla de 5 reglas, cada una con id, versión, dueño y los eventos
  que la disparan. Corre sobre los eventos de las últimas 72 h; cada acción lleva
  `correlacion` = el evento que la originó y deja un `regla.disparada` con el rastro.

  | Regla | Cuando | Hace |
  |---|---|---|
  | `medida-visual` | se entrega algo de interfaz (o `toca_interfaz`) sin evidencia del laboratorio | propone la tarea `<tarea>-medida-<n>` |
  | `tres-devoluciones` | una tarea va por su 3.ª devolución | la bloquea y avisa |
  | `presupuesto` | un latido o punto de control pasa de `presupuesto.minutos` | la pausa y avisa |
  | `integridad` | se abre una incidencia de origen `integridad` | pausa suave de su app (o general) y avisa |
  | `latido-perdido` | un `proceso.alerta` | abre incidencia con huella `proceso:<x>:<falta\|falla>` |

- **Contra los bucles:** cadena de 5 eslabones como mucho (siguiendo `correlacion`), una vez por
  regla y entidad cada 24 h, 10 disparos por regla y día. Al tocar un tope, `regla.parada` y aviso;
  solo Javier o dirección la reactivan (`regla.reactivada`). Tests: `test_motor.Bucles`.
- **Latidos.** `proceso:<nombre>` guarda el último. Los procesos propios lo escriben al acabar
  (bien o mal: el diario escribe «falla» si se cae); los de GitHub y del Programador de tareas los
  copia el registro diario del PC (`gh run list`, `Get-ScheduledTaskInfo`), sin tocarlos.
- **Dos vigilantes en dos sitios.** `latidos.yml` (GitHub, cada 6 h): motor + vigilante + su
  propio latido. El registro diario del PC: copia latidos + centinela (que el de GitHub siga
  latiendo) + emergencia. Una alerta por cada último latido visto: no repite cada 6 h.
- **Reloj puntual (S-1311).** El cron de GitHub de esta cuenta llega 8-12 h tarde o no llega
  (S-1274). El Worker de Telegram lo suple: sus Cron Triggers (`[triggers]` de
  `telegram/wrangler.toml`, en UTC, iguales a `RELOJ` de `worker.mjs`) lanzan un
  `repository_dispatch` `reloj-latidos` cada 6 h y `reloj-planificador` a las 6:30; los dos
  workflows lo escuchan (latidos escribe y avisa, el planificador simula, como con el cron). El
  cron de GitHub queda de respaldo: un run repetido no duplica disparos ni avisos, y gasta
  ~1 min de Actions. Si GitHub no acepta el despacho, la invocación sale fallida en Cloudflare.
  Se enciende con `npx wrangler deploy` desde `telegram/` (mismo token, sin secretos nuevos).
- **Pausa.** Niveles: suave (no arranca nada nuevo), dura (lo que corre guarda punto de control y
  para: `org latido` sale con 4) y emergencia (además, `gh workflow disable` de lo que publica,
  `politica/pausa.json`). Ámbitos: `general`, `app:<slug>`, `proyecto:<id>`, `tipo:<tipo>`,
  `ejecucion:<tarea>`. La pide cualquiera (no el importador ni el revisor); solo Javier la retira.
  La respetan el planificador (por ámbito), el latido del trabajador y el validador de GitHub.
  Parar lo que corre es cooperativo: el trabajador se entera en su próximo `org latido` (que no
  hace `traer`: una pausa puesta desde GitHub o Telegram llega cuando sincroniza); uno que no
  late no se entera, y caduca a los 20 min. Si la subida final de `latidos.yml` falla, el
  siguiente run puede repetir un aviso.
- **Avisos:** siempre a `.indice/avisos.log`; con `--avisar`, por TSPBot (secretos en GitHub;
  `scripts/tsp_aviso.py` del central en el PC).

| N.º | Decisión (S-1273) | Descartada | Por qué |
|---|---|---|---|
| D-40 | «La misma entidad» de 02 §8.4 es la que la regla toca (su primera acción) | La que dispara | Con la que dispara, una segunda entrega legítima en 24 h pararía la regla de medida visual |
| D-41 | Tope de 10 disparos por regla y día | Otro número | 02 §8.4 no lo fija; se ajusta con el contador de utilidad |
| D-42 | Una regla poco útil no se apaga sola: el contador la muestra y decide Javier o dirección | Apagado automático por ratio | 05 §7 pide apagarla, pero sin historial no hay umbral fiable |
| D-43 | Los latidos de GitHub y del Programador los copia el diario del PC | Que el vigilante de GitHub los lea | El token del workflow no ve los runs del repo central; y así no se toca ningún proceso existente |
| D-44 | Margen de 50 h para lo que corre en el PC | 12 h | El PC se apaga el fin de semana; un margen corto avisaría cada lunes |
| D-45 | Emergencia: desactivar workflows con `gh` desde el PC al activarla (`--aplicar`) o en el diario | Desde GitHub | Desactivar workflows de otros repos pide un token que hoy no existe (un secreto nuevo necesita su sí) |
| D-46 | Una pausa con un ámbito que no se entiende para todo | Ignorarla | Mejor parar de más que de menos; el esquema ya rechaza los ámbitos mal escritos |

## Cabecera de un evento

`id` (16 hex) · `tipo` · `version_esquema` · `fecha` (UTC, microsegundos) · `autor {papel,
identidad}` · `entidad {tipo, id}` · `correlacion` (id del evento que lo originó, o null) ·
`clave_idempotencia` · `datos`.

- **Idempotencia:** la misma clave con el mismo contenido no hace nada; con otro contenido se
  rechaza. Si dos máquinas usan la misma clave sin verse, al juntarse cuenta la primera.
- **Orden:** por `(fecha, id)`. `org` adelanta la fecha a la del último evento de esa entidad (y a
  la del correlacionado), así que un reloj atrasado no desordena. Si un `pull` trae eventos
  anteriores a los ya indexados, el índice se rehace solo.

## Papeles y transiciones

`py -m org tipos` da la tabla completa. Lo esencial (02 §3.1 bis):

| Papel | Puede escribir |
|---|---|
| trabajador | latido, punto de control, entrega, pausa, bloqueo, decisión A/B, incidencia; pedir, renovar, liberar y retirar su reserva |
| validador / laboratorio | evidencia verificada, verificada, devuelta, integrada (y cerrada, el validador); con sello (S-1270) |
| revisor | revisión emitida (ok, changes o reject sobre una cabeza); nunca quien hizo la tarea |
| planificador | aprobada (M6), lista, asignada, caducada, pausa, bloqueo; reservas (también soltar la de otro) |
| direccion / motor | propuesta de tarea y su valoración (dirección también descarta); el motor, incidencias |
| javier | objetivo, propuesta, aprobada, descartada, pausa, cerrada, decisión C |
| fabrica | nada aún (ficha de release: P6-1) |

Tarea: `propuesta → aprobada → lista → en_curso → entregada → verificada → integrada → cerrada`, con
`en_pausa`, `bloqueada`, `caducada` y `devuelta` volviendo a `lista`, y `descartada`.

## Rechazados: esquema y conflicto

- **esquema:** el fichero está mal (JSON ilegible, cabecera, tipo, versión, papel, datos, nombre
  que no corresponde). No cuenta y `org subir` se niega a subirlo.
- **conflicto:** el evento es correcto pero no encaja: dos máquinas movieron la misma tarea sin
  verse y, al juntarse, el que queda detrás ya no vale (o repite clave). No cuenta, se sube igual
  y todas las máquinas lo ven en `estado/rechazados.json`. Resolverlo es escribir un evento nuevo.
- Si un fichero ya indexado cambia o desaparece, el índice se rehace solo; vigilar que nadie toque
  la historia es cosa de git (`org subir` avisa).
- **sello:** evento de un papel sellado sin la firma de su clave (S-1270). No cuenta y `org subir`
  se niega a subirlo sin la clave; si después llega firmado, el índice lo vuelve a mirar.

## Decisiones tomadas (S-1264, revisables)

D-1 a D-7 aprobadas por Javier (2026-11-23, formulario de decisiones: «Sí, todas»).

| N.º | Decisión | Descartada | Por qué |
|---|---|---|---|
| D-1 | `estado/` y `.indice/` fuera de git | Commitear `estado/` | Dos escritores tocarían el mismo fichero (02 §3.1) |
| D-2 | Un tipo de evento por transición (`tarea.verificada`…) | Un genérico «cambio de estado» | El papel se comprueba por tipo (02 §3.1 bis) |
| D-3 | `--clave` obligatoria | Deducirla del contenido | Dos latidos iguales chocarían |
| D-4 | `tarea.cerrada` la escriben validador y Javier | Solo Javier | 02 no dice quién; cerrar tras integrar es automático |
| D-5 | `en_pausa`, `bloqueada`, `caducada` y `devuelta` vuelven por `tarea.lista` | Un `tarea.reanudada` | Menos tipos; el planificador decide cuándo sigue |
| D-6 | Además del diagrama de 02 §3.3: devuelta desde verificada (02 §8.4), bloqueada desde entregada por el validador (02 §9 ter, devoluciones antes de bloquear), descartada desde lista | Ceñirse al diagrama | Casos que el propio 02 describe en otras secciones |
| D-7 | Conflictos se suben; mal formados no | Bloquear toda subida con rechazados | Un conflicto no se puede «arreglar» sin borrar historia |
| D-8 | Del tablero y de Lion solo estructura, fechas, cifras y una huella del texto | Copiar títulos | Pueden llevar nombres o textos de clientes (prompt P2-2) |
| D-9 | Papel nuevo `importador`, que solo escribe tipos espejo (`tarjeta.*`, `ejecucion.*`, `informe.*`) | Importar como `tarea.*` | El ciclo de tareas lo escribirá la organización nueva; mezclarlo falsearía la comparación |
| D-10 | El estado del espejo es la columna (o el estado de Lion) tal cual, y cualquier cambio vale | Validar el ciclo al importar | El tablero manda: un salto raro se informa como anomalía, no se rechaza |
| D-11 | Primera pasada: una foto por tarjeta con todas sus notas de transición dentro; después, solo los movimientos nuevos | Un evento por nota histórica | 9.000 eventos de golpe frente a 1.328; la historia queda igual de completa |
| D-12 | Columnas del tablero a estados de 02 §3.3: Backlog y Propuestas → propuesta, Empezar → aprobada, En curso → en_curso, Pendiente → bloqueada, Por validar → entregada, Terminada → cerrada | Mapa más fino | El tablero no distingue lista, verificada ni integrada |
| D-13 | Los informes diarios van a `informes/` (en git) | Dejarlos en `estado/` | `recalcular` borra `estado/` |
| D-14 | Cadencia esperada de los vigías: soporte 2 días, releases 5, contenidos, fichas y tablero 8 | Un plazo único | Cada vigía corre con su propio ritmo (diario, lunes y jueves, semanal) |
| D-15 | Lista blanca por patrón: un campo de texto solo entra si parece un identificador corto (estado, app, etiqueta, carpeta, rama); el autor de un movimiento, solo `claude`, `javier` u `otro` | Confiar en que hoy los valores son benignos | Una rama de Lion ya llevaba prosa del agente (revisión en frío) |
| D-16 | Propuestas → En curso sin Empezar se cuenta aparte como ruido conocido | Listarlo con las demás anomalías | PAA M6 y los prompts lanzados por Javier lo hacen legítimo; tapaba lo demás (270 de 426) |
| D-17 | El puente escribe `tarea.*` con planificador, dirección y trabajador (S-1271) | Esperar al planificador de P5-1 | Javier: «no quiero aplazarla»; P5-1 lo sustituirá |
| D-18 | Una propuesta en Pendiente sigue siendo propuesta | Pendiente = bloqueada siempre (D-12) | Pendiente es también «pregunta sobre una idea» (CLAUDE.md del central) |
| D-19 | Validador en modo tablero sin repetir pruebas | Repetir los checks del central en GitHub | Ya pasaron al fusionar; los del central no corren en el runner tal cual |
| D-20 | Etapa 2 = Clever Cat y Silent Frog | Otras dos apps | Las apps piloto de siempre (Aquiles, Iris), con pocas tarjetas abiertas |

Pendiente de llevar a `02-arquitectura.md` cuando se toque (lo lleva la sesión que lo edite).

## Límites conocidos

- **La identidad es declarada.** En el PC todas las sesiones son el usuario de Javier: `org`
  comprueba el papel que se declara, no quién es de verdad. La separación fuerte (credencial por
  papel, rama principal protegida y paso de entrada que revalida cada evento) es de la fase 4.
  El sello (S-1270) ya cubre validador, laboratorio y javier cuando se activa.
- Cada escritura recorre `eventos/` para ver si hay ficheros nuevos; con cientos de miles de
  eventos habrá que cambiarlo. El importador escribe en lote (`escribir_lote`): un recorrido por
  pasada.
- **Lectores de las cuatro listas por patrón de texto.** Si cambia el formato de una tabla, salen
  hallazgos falsos o la lista sale vacía; en `CONTEXT.md` §8 la «versión» es la primera que aparece
  en la fila, que puede ser una antigua citada.
- **Coste por ejecución:** Lion no guarda coste ni tokens en sus carpetas de tarea; solo se apuntan
  los minutos entre creación y última actualización.
- **Enlace Lion ↔ tablero débil:** pocas tareas de Lion llevan su tarjeta.

## Tests

`py -m unittest discover -s tests -v`
