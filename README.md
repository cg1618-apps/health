# health

Body measurements — weight, blood pressure, heart rate, sleep — and exercise.
One of the cg1618 apps; the platform repository registers it in `apps.yml` as
`health`: `health.cg1618.com`, port 8004, database `health`, behind
Cloudflare Access.

FastAPI, PostgreSQL and Alembic on the backend, React and Vite on the
frontend. Today it is the skeleton only: a health probe and a home page.
`CLAUDE.md` has the commands and the rules; `docs/` describes everything
that exists.
