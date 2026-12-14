# Testing

**What this is for.** Which databases the tests build, how the migration hook
and the chain are kept honest, what CI runs on a pull request, and when it runs
nothing.

```bash
venv/Scripts/python.exe -m pytest -q        # backend, all of it
venv/Scripts/ruff.exe check . ; venv/Scripts/ruff.exe format --check .
cd frontend && npm run lint && npm test && npm run build
```

`pytest.ini` sits at the repository root so pytest stops there: the checkout
lives inside the platform repository, which has a `pytest.ini` of its own.

## One database per run

Every database a test touches is created by `tests/databases.py` under a name
no other run can hold, `health_test_<epoch>_<hex>`, and dropped `WITH (FORCE)`
when its user is done with it. There is no fixed `health_test`, and no name is
read from `.env`: the server and credentials are the app's own settings with
only the database name swapped, and a `localhost` host becomes `127.0.0.1`.
Two runs - two worktrees, two sessions, CI beside a laptop - therefore never
build into the same database.

- **The run's database** is `test_engine` in `tests/api/conftest.py`: created
  once per session, built with `Base.metadata.create_all`, dropped when the
  session ends. `db` and `client` hand out a session inside a transaction that
  is rolled back when the test ends.
- **Scratch databases** are `scratch_database` in `tests/conftest.py`: one
  empty database per test, for the tests that build the chain themselves.
- **Leftovers.** The first fixture in a run that creates a database
  (`test_databases`, session-scoped) drops every `health_test_*` database that
  has no connections and is more than two hours old. One with a connection, or
  a younger one, belongs to a run in progress and is left alone.

`tests/unit/test_database_names.py` pins the names and the refusal to drop
anything else; `tests/api/test_run_databases.py` pins the leftover rule against
a real server, each refusal beside its mirror. No test writes outside
`tmp_path` and none creates a cluster-wide object.

## Unit tests and database tests

The split is by directory:

- **`tests/unit/`** needs no PostgreSQL.
- **`tests/api/`** and the two migration files at the top of `tests/` need it:
  through `test_engine`, or through `scratch_database`.

A new test goes in `tests/unit/` exactly when it needs no database.

## The migration hook is run, not read

`tests/unit/test_migrations_hook.py` executes `deploy/migrations` through bash
with a stub standing in for `docker`, so every subcommand's real control flow,
quoting and exit code is exercised without a container. **Each run is a copy
of the hook in a sandbox under `tmp_path`**: in place, the hook would source
the developer's real `.env`.

- `current` answers `base` with no `alembic_version` table and with an empty
  one, and the revision when one is applied — the mirror, without which a hook
  hard-coded to `base` would pass.
- `added` runs against a throwaway git repository: it lists an added revision
  file, prints nothing and exits 0 when none is added, ignores a deleted one,
  and calls `docker` in none of those cases (the stub fails if it is called).
- `downgrade` runs against a sandbox chain `a <- b <- c` with **`b` marked
  `irreversible = True`. The marked revision is load-bearing**: the
  repository's own chain holds nothing marked, so a refusal test against it
  would pass with the refusal deleted. Downgrading to `a` or `base` is refused
  with nothing reversed; downgrading to `b` — the mirror — reverses; and a
  comment that merely mentions the marker does not count as one.

## Migration tests

`tests/test_migrations_build_the_schema.py` holds the generic guards: the
chain builds from zero into a scratch database (and the stamp is read back from
that database, so a run that ignored `DATABASE_URL` cannot pass), there is
exactly one head, and the migrated schema matches the models. A test that
exercises what one revision does to existing data goes beside them, in the same
branch as its revision.

A test finds a revision through Alembic's script directory
(`tests/revisions.py`: `head_revision`, `revision_before`), never by writing an
id in: reparenting a revision to fix two heads changes its parent, and a
literal would then exercise the wrong step and stay green.

**The round trip covers the release** (`tests/test_migration_round_trip.py`).
It upgrades a scratch database to head, downgrades to the revision
`origin/main` is at — found by which revision files `main` holds — upgrades
again, and compares every table, column, constraint and index. While `main`
holds no revision the target is `base`; when `origin/main` cannot be read it
falls back to one step and warns. Before the first real table the schema is
`alembic_version` alone, so the test's floor is that table; the stamp check is
what proves the downgrade happened.

`tests/api/test_health_against_the_database.py` runs the health probe's real
reads: a database at head answers 200, a never-migrated one and one downgraded
to `base` answer 503.

## A refusal test needs something to refuse

Besides the hook's marked revision above:

- `tests/unit/test_spa_routing.py` asserts both halves of the catch-all's
  confinement. **The `.env` file the traversal test writes beside the bundle
  is load-bearing**: `is_file()` is False for a path that does not exist, so
  without a real file to leak the test would pass against an unguarded
  handler.
- `tests/unit/test_contract.py` proves its secret detector can fire before
  asserting that `.env.example` carries no secret.
- `tests/unit/test_logging_config.py` proves the f-string detector can fire,
  and `tests/unit/test_request_id.py` that a 64-character id is accepted.

## The contract tests

`tests/unit/test_contract.py` writes the platform registry's values for this
app down once — port 8004, Vite 5177, health path `/api/health`, database
`health`, image `health-app:local` — and pins every file here that restates
one: the compose file, the health router, the log label, the config defaults,
`vite.config.js`, `dev.ps1`. It also pins the deploy workflow to the platform's
reusable one with `app: health`, that no `pull_request` job names anything but
`ubuntu-latest`, that the CI job is `test`, LF endings on the shell scripts,
and that the frontend lockfile matches `package.json`.
`tests/unit/test_prod_compose.py` pins the compose file's invariants. The
apps.yml entry itself lives in the platform repository, which CI here cannot
read; a change to it is a change to the constants at the top of
`test_contract.py`.

## Frontend tests

Vitest under jsdom (`frontend/src/**/*.test.{js,jsx}`): the API client, the
navigation match, the token rule (`theme-tokens.test.js`: no numbered grey or
raw hex in any component), and the pages through the real route table with
`fetch` stubbed — each "server is up" assertion beside its 503 mirror.

## What CI runs

`.github/workflows/ci.yml` (workflow name `Tests`) runs on every pull request
and every merge-queue run (`merge_group`), on `ubuntu-latest`. Its one job is
`test`, the check the rulesets require on `main` and `dev`.

After deciding whether anything but documentation changed, it checks that
`deploy/migrations` and `entrypoint.sh` are `100755` in the commit (`git
ls-tree`, never `ls-files`), that there is exactly one Alembic head, `ruff
check .`, `ruff format --check .`, shellcheck on both scripts, **the full
backend suite**, then `npm ci`, the frontend lint, the frontend tests and the
build. Unlike `media`, `travel` and `art`, there is no per-pull-request
selection: the whole suite takes well under a minute
(`notes/decisions/2026-12-14-ci-runs-the-full-suite.md`).

### A documentation-only pull request skips the job

The first step diffs the pull request against its base (`git diff --name-only
<base>...<head>`, with the checkout at `fetch-depth: 0`). When every changed
path is under `docs/` or ends in `.md` — `README.md` and `CLAUDE.md` included —
every other step is skipped and `test` reports passed within seconds. Any other
file runs the whole job, and so does an empty diff. It is a step condition, not
a workflow-level `paths-ignore`: a workflow that does not run reports nothing,
and a required check never reported blocks the pull request for ever.
