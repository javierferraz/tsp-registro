# CONTEXT.md — tsp-registro

Read this before touching any code. Fuente única de contexto operativo; el detalle por pieza y las decisiones D-1…D-33 están en `README.md`.

> **BEFORE ANY WRITE — semaphore protocol is mandatory (see §Conventions and `semaforo.md`)**
> Every `Edit`, `Write`, `git mv`, or `rm` requires taking the file first with `sema.py tomar` (see `CLAUDE.md`).
> No exceptions — not even when you think you are the only agent active.

## 1. Resumen

Registro central de The Stromboli Project (PAA2, fase 2; origen: tarjeta S-1264). Guarda la historia de tareas, tarjetas, ejecuciones, reservas y pausas como **un fichero JSON por evento** y calcula el estado a partir de ellos. Según el README **está en observación: aún no sustituye al tablero** ni a las carpetas de tarea de Roaring Lion, salvo en los repos migrados por etapas (puente, S-1271). Diseño de referencia (fuera de este repo): `2606-thestromboliproject/docs/organizacion/02-arquitectura.md`.

## 2. Stack

- Python 3.10+ solo con biblioteca estándar (README). Pruebas: `unittest`.
- Índice SQLite local (`.indice/`) y estado calculado (`estado/`): desechables, fuera de git.
- `telegram/`: Worker de Cloudflare en JS (`worker.mjs`, desplegado con wrangler; pruebas con `node --test telegram/`).
- GitHub Actions (`.github/workflows/`): `latidos`, `planificador`, `sello`, `telegram`, `validador`.

## 3. Punto de entrada y estructura

- Entrada: `py -m org <orden>` (`org/__main__.py`; `py -m org -h` lista las órdenes).
- `eventos/AAAA/MM/DD/*.json`: el registro (append-only; ~5.000 ficheros en git). `informes/`: informes diarios de comparación (en git).
- `org/`: un módulo por pieza. `registro` (escritura, índice, estado), `esquemas` (tipos, papeles, transiciones), `estado`, `importar`/`comparar`/`cartera` (S-1265), `parte` (HTML diario), `telegram` (botones), `trabajo` y `recursos` (latidos, reservas), `validador` y `sello`, `puente` (tablero ⇄ registro), `planificador`, `motor`, `latidos`, `pausa`, `avisos`.
- `politica/`: `firmantes`, `pausa.json`, `procesos.json`. `tests/`: un `test_*.py` por pieza.
- `.claude/checks.json`: la prueba `python -m unittest discover -s tests` (la repite el validador central).

## 4. Flujos principales

- **Escritura:** `org escribir` valida cabecera, versión, papel y transición, y crea el fichero. Lo que no pasa queda en `rechazados`. `org subir` hace commit y push de los eventos nuevos y se niega a subir modificados o rechazados.
- **Lectura:** `org estado` / `org recalcular` reconstruyen índice y `estado/` desde `eventos/`.
- **Importación diaria:** `org diario` (importar + comparar + cartera + parte + subir) lee tablero y carpetas de Lion del disco, y el repo central desde `origin/main`. Según el README corre como tarea programada «TSP registro diario» a las 07:15; no lo he comprobado en el Programador de tareas.
- **Tareas:** ciclo `propuesta → aprobada → lista → en_curso → entregada → verificada → integrada → cerrada` (más `en_pausa`, `bloqueada`, `caducada`, `devuelta`, `descartada`). `org planificar` asigna, `org validar` verifica, `org puente` sincroniza con el tablero.
- **Telegram:** botón → Worker de Cloudflare → `repository_dispatch` → `telegram.yml` → `org telegram` → evento + aviso.

## 5. Convenciones técnicas

- **Multi-agent semaphore — MANDATORY before every write:**
  Before any `Edit`, `Write`, `git mv`, or `rm` on productive files, take them with
  `py C:/xampp/htdocs/agentes-comun/sema.py tomar <file>... --desc "…" --est 1|2|3 --agente claude-<card>`
  (Bash timeout 600000; it retries by itself). Exit 0 = go ahead; exit 2 = busy, report who holds it and don't edit.
  Locks are released by the Stop/SessionEnd hooks once the file is committed. Never write lock lines by hand.
  Full spec + edge cases: `semaforo.md`. The system is cooperative — it only works if **every agent follows it always**, even when alone.
- **Pendientes otros agentes:** buzón asíncrono entre agentes (§7). Al cerrar cada tarea principal se revisa, se resume al usuario y se pide confirmación; nunca se ejecuta por cuenta propia.
- **Nunca escribir ni editar a mano un fichero de `eventos/`:** todo entra por `org escribir`.
- **Un cambio de esquema añade una versión nueva del tipo;** se admiten dos a la vez y nunca cambia el significado de una versión publicada.
- **«verificada» solo la escribe `org validar`** (papel validador, con sello si está activo). Un trabajador nunca escribe con papel validador, laboratorio ni javier, ni toca `politica/firmantes` (S-1270).
- Tests en verde antes del commit: `py -m unittest discover -s tests`. Ni credenciales ni `.env` en el repo.
- Privacidad (D-8): del tablero y de Lion nunca entran títulos, cuerpos, notas ni correos; solo estructura, fechas, cifras y una huella del texto.

## 6. Estado actual

- Rama `main` con remoto `origin`; sin tags de versión (`v*`).
- Las confirmaciones recientes del historial son sobre todo `org: N evento(s)` (subidas automáticas del registro, 559 commits en total); lo último de código visible en el log es S-1311 (reloj puntual del Worker) y S-1271 (puente).
- Piezas descritas en el README: S-1264 registro, S-1265 importador/comparación, S-1266 parte, S-1268 botones de Telegram, S-1269 trabajo y reservas, S-1270 validador y sello, S-1271 puente, S-1272 planificador, S-1273 motor, latidos y pausa.
- `estado/` y `.indice/` existen en esta copia local pero están ignorados por git.

## 7. Pendientes otros agentes

> Buzón asíncrono entre agentes. Cuando un agente detecta una tarea que pertenece
> a otro, la deja anotada aquí. Cada agente, al terminar su tarea principal,
> revisa esta sección, lee las entradas dirigidas a él y pide confirmación al
> usuario antes de abordarlas.

- *(vacío de momento)*

## 8. Riesgos y límites conocidos

Resumen del README §«Límites conocidos»:

- La identidad es declarada: `org` comprueba el papel que se declara, no quién es.
- Cada escritura recorre `eventos/`; con cientos de miles de eventos habrá que cambiarlo.
- Los lectores de las cuatro listas del repo central van por patrón de texto y pueden dar hallazgos falsos si cambia el formato.
- No se guarda coste ni tokens de Lion; el enlace Lion ↔ tablero es débil.
- Las reservas y la caducidad dependen del reloj de cada máquina y de que todos los procesos usen `org`.

## 9. Incertidumbres

- No he ejecutado los tests ni los workflows al escribir este documento: lo anterior sale del código, el README y `git log`.
- No consta si la tarea programada diaria y el Worker de Telegram están hoy activos o desplegados (el README dice que los enciende Javier).
- Los números de decisión D-17 a D-20 aparecen repetidos en el README (S-1265 y S-1266 usan los mismos); al citarlos, indica la tarjeta.
