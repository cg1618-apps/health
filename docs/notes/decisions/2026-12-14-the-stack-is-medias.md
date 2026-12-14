# The stack is the media tracker's: FastAPI, PostgreSQL, React + Vite, Alembic

health runs the same stack as `media`, and as `travel` and `art` after it, so
its patterns are copied rather than reinvented and the platform's app contract
is met by an app shaped like the ones already deploying through it.

Nothing about body measurements or exercise asks for a different shape. The
modules are records and charts over time — a catalogue with numbers — which is
what the other apps already are. If one feature later wants something else
(a live workout timer, as `art`'s stopwatch did), that is decided for that
feature and recorded here, not by changing the stack under the rest.

The accepted cost: a build step, a second port in development, and a
`frontend_dist/` that goes stale when nobody rebuilds.

Rejected:

- **Django, or a server-rendered frontend** — the same reasons `art` and
  `travel` rejected them, and a fourth shape on a box whose point is one shape.
- **Spreadsheets, or a health app's export, as the store** — the data is the
  owner's, and on this box it lives in the app's own PostgreSQL database.
