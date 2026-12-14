# AGENTS.md — tsp-registro

Entry point genérico para agentes. Antes de empezar cualquier tarea, lee `CONTEXT.md` (arquitectura,
convenciones y estado actual) y, para el detalle de cada pieza, `README.md`.

## Semáforo — obligatorio antes de cualquier escritura

Before any Edit / Write / git mv / rm on productive repo files, take them:

    py C:/xampp/htdocs/agentes-comun/sema.py tomar <file>... --desc "…" --est 1|2|3 --agente claude-<card>

It waits and retries by itself (up to 9 min; run it with a 600000 ms timeout).
Exit 0 = go ahead; exit 2 = busy: report who holds it, don't edit.
Released automatically once you commit (Stop hook) or the session ends. Never write lock lines by hand.
`sema.py estado [<file>...]` lists open locks; the flag that takes a file despite foreign uncommitted
changes is only for when Javier says so. Full detail: `semaforo.md`. Skipping this breaks the system for everyone.

## Reglas del repo

- Nunca escribas ni edites a mano un fichero de `eventos/`: todo evento entra con `py -m org escribir …`.
- Tests en verde antes del commit: `py -m unittest discover -s tests`.
- Después de cada commit, actualiza `CONTEXT.md` solo si ha cambiado la estructura o el estado.
- Ni credenciales ni `.env` en el repo.

## Al cerrar cada tarea principal

Antes de devolver el control al usuario, revisa la sección **«Pendientes otros agentes»** de
`CONTEXT.md`. Si hay entradas dirigidas a ti, léelas y analízalas (sin ejecutarlas), resume al
usuario y pide confirmación explícita antes de abordarlas. Nunca las ejecutes por tu cuenta. Al
completarlas, borra la entrada en el mismo lock.
