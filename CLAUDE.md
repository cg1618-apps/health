# CLAUDE.md — health

**The generic rules are not in this file.** Git workflow, branch and pull
request discipline, concurrent sessions, the credentials rule, worktrees and
documentation discipline live in `cg1618-apps/platform`'s `CLAUDE.md`, one
directory up. Claude Code loads it first and this file second, so everything
there applies here unless this says otherwise.

## What this application is

**health** records the owner's body and exercise: body measurements — weight,
blood pressure, heart rate, sleep — and exercise.

## Status

**The skeleton only.** The app serves `/api/health` and a home page that says
it has nothing yet; there are no tables, pages or endpoints beyond that. The
modules wait for a design pass with the owner (`docs/to-do-next.md`). Each
module gets its own design pass immediately before it is built — brainstorm
into `docs/superpowers/specs/`, then plan, then implement.

## The contract this app owes the platform

Its entry in the platform's `apps.yml`: `health.cg1618.com`, port **8004**,
database `health`, `health_path: /api/health`, `migrations: true`,
`exposure: cloudflare-access`. What that obliges, none of it naming a
framework:

1. **A container listening on port 8004**, publishing nothing to the host,
   built as `health-app:local` and joined to the `cg1618` network as
   `health-app`.
2. **`/api/health`** answering 200 only when the app can actually serve — the
   database reachable and at the revision the code ships.
3. **`DATABASE_URL` read from the environment** (or the `POSTGRES_*` parts).
4. **An executable `deploy/migrations`**, because the registry says
   `migrations: true`.
5. **A `main` branch that is production**, moving only by pull request, and a
   `production` environment with the owner as required reviewer.

`tests/unit/test_contract.py` holds the registry's values once and pins every
file here that restates one. Change both together. The platform's
`docs/registry.md` and `docs/shared-stack.md` hold the detail.

## Stack

**FastAPI + PostgreSQL on the backend, React + Vite on the frontend, Alembic
for migrations** — the media tracker's shape, with the skeleton copied from
`art` (which copied `travel`) and the frontend foundation `art`'s (which is
`food`'s). Why, and where it differs from each, is in `docs/notes/decisions/`.

## Who can see it

**Nobody but the owner, permanently.** `exposure: cloudflare-access`, and
health data is on the platform's never-public list, so the registry refuses
`public` for this app. Cloudflare authenticates before a request reaches the
box: there is no login page, no session, no password and no auth code here,
and nothing is built for sharing — no `/s/...` prefix, no visibility column.
See `docs/notes/decisions/2026-12-14-cloudflare-access-and-no-auth-code.md`.

## Ports

Both come from `apps.yml`, and both are box-wide: every app may run on one
laptop at once, so neither may be changed to dodge a collision.

- **8004** — uvicorn. The registry port, the `PORT` the production container
  is given, and the port the `health-app` alias is routed to.
- **5177** — the Vite dev server, `5173 + (8004 - 8000)`, with `strictPort`
  so a taken port aborts rather than silently moving. It proxies `/api` to
  8004.

`dev.ps1` refuses to start when 8004 is already taken, rather than failing to
bind and surfacing only as proxy errors.

## Commands

```bash
.\dev.cmd                                  # platform dev db + uvicorn + vite
venv/Scripts/python.exe -m pytest -q       # tests
venv/Scripts/ruff.exe check .              # lint
venv/Scripts/ruff.exe format --check .     # format
venv/Scripts/python.exe -m alembic upgrade head
cd frontend && npm run build               # writes frontend_dist/ for uvicorn
cd frontend && npm run lint && npm test    # oxlint, vitest
```

Set up a machine with `py -3.13 -m venv venv`, `venv/Scripts/pip install -r
requirements-dev.txt`, `npm install` in `frontend/`, and
`docker exec cg1618-dev-db createdb -U postgres health` against the platform's
development database. `.env` is per-machine; `.env.example` describes every
variable.

**After any frontend change run `npm run build`**: uvicorn on 8004 serves the
prebuilt bundle in `frontend_dist/`, which the Vite dev server on 5177 does not
use. `frontend_dist/`, `venv/` and `node_modules/` are gitignored and rebuilt
per machine.

## Migrations

Alembic, single head. The chain starts at `0001_baseline`, which is
deliberately empty: it exists so the from-zero test and the release round trip
mean something from the first commit.

```bash
venv/Scripts/python.exe -m alembic heads     # more than one line = broken
venv/Scripts/python.exe -m alembic revision --autogenerate -m "describe change"
```

- **Name a revision `<nnnn>_<slug>.py` with that id**, as `0001_baseline` is.
- **A revision whose downgrade would invent data rather than reverse a shape
  carries the line `irreversible = True`.** `deploy/migrations downgrade`
  refuses any range holding one, before reversing anything.
- **A new model is imported in `app/models/__init__.py`**, or autogenerate
  does not see it.
- **A branch that adds a revision runs `alembic heads` after taking `dev` in**,
  and fixes two heads by reparenting, never renumbering.

`deploy/migrations` is the hook the platform's deploy and rollback call —
`current`, `added`, `downgrade`; `docs/deployment-selfhost.md` describes each.
It **must** be mode `100755` in the commit; verify with
`git ls-tree HEAD -- deploy/migrations`, never `git ls-files`, which reads the
index. Fix a wrong mode with `git update-index --chmod=+x deploy/migrations`.
`entrypoint.sh` is held to the same rule.
