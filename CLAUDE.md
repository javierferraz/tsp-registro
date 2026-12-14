# CLAUDE.md — tsp-registro

Registro central de The Stromboli Project (PAA2). Lee `CONTEXT.md` y `README.md` antes de tocar nada.

- **Nunca escribas ni edites a mano un fichero de `eventos/`.** Todo evento entra con
  `py -m org escribir …`; `org subir` se niega a subir eventos modificados o rechazados.
- **Código (`org/`, `tests/`):** semáforo antes de cada escritura (sección de abajo) y tests en
  verde (`py -m unittest discover -s tests`) antes del commit.
- Un cambio de esquema añade una versión nueva del tipo; se admiten dos a la vez y la vieja se
  retira con aviso (02 §3.1 ter). Nunca se cambia el significado de una versión publicada.
- **«verificada» solo la escribe `org validar`** (papel validador, con sello cuando está
  activo). Un trabajador nunca escribe con papel validador, laboratorio ni javier, ni toca
  `politica/firmantes` (S-1270).
- Ni credenciales ni `.env` en el repo.

## SEMAPHORE — mandatory before every write (no exceptions)

Before **any** `Edit`, `Write`, `git mv`, or `rm` on productive repo files, take them with
the command — always, even when you believe you are the only agent (S-760, 2026-10-17):

```
py C:/xampp/htdocs/agentes-comun/sema.py tomar <file>... --desc "what you do" --est 1|2|3 --agente claude-<card>
```

- **Run it with the Bash timeout at 600000.** It waits and retries by itself every 10 s for up to
  9 min. Exit 0 = taken, go ahead. Exit 2 = still busy: tell Javier who holds it and why (the
  command prints it), don't edit. Never write lock lines by hand any more.
- **Busy means:** an Open lock of a session that is still alive, an old hand-written lock inside its
  TTL, or **uncommitted changes that are not yours** (a sleeping or unfinished session's work).
  Locks of dead sessions are closed automatically.
- **Release:** you don't have to. The Stop hook releases your locks on files that no longer have
  pending changes (i.e. once you commit), and SessionEnd releases all of them. To release
  earlier: `sema.py soltar <file>...` (or `--todo`).
- The flag that takes a file despite foreign uncommitted changes is **only** for when Javier says so.
- `sema.py estado [<file>...]` lists the open locks with their owner alive or dead.

Skipping this — even "just this once" — breaks the guarantee for every other agent. See `semaforo.md`.

## Pending items for other agents — review when closing every main task

Before handing control back, review §«Pendientes otros agentes» in `CONTEXT.md`. If there are
entries addressed to you: read and analyse them (do not execute), summarise to the user and ask
for explicit confirmation. Never tackle them autonomously. When completed, delete the entry in the
same lock.
