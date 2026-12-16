# The skeleton is art's, which is travel's, with health's names

The files that make up the skeleton — `app/config.py`, `app/database.py`, the
logging pair, the `create_app(dist)` factory, the revision-comparing health
probe, `alembic/`, `deploy/migrations`, `dockerfile`, `entrypoint.sh`,
`docker-compose.prod.yml`, `dev.ps1`, the workflows and the test harness — are
copied from `art`, which copied them from `travel`. Those are the two newest
apps on the same stack and both have been through a first deploy, so their
shape carries the production failures already taken out of it: the `current`
arm answering `base` on an empty database, the `added` arm ignoring a deleted
revision, the catch-all serving real files and confining the path, uvicorn's
loggers taken over.

`media` stays the reference for *conventions*; this is about which repository
to copy *files* from. `media`'s carry months of features this app has no use
for.

Where art and travel differ, health takes:

- **travel's `/api/health`**, because the platform's `apps.yml` declares it for
  health. So the catch-all guards the `api` prefix alone, and Vite proxies
  `/api` alone; art's extra `health` prefix guard is not needed.
- **travel's `127.0.0.1` default host**, not art's `localhost`: Windows
  resolves `localhost` to `::1` first and the dev database listens on IPv4
  only.
- **art's test layout** — `tests/unit/` needing no database, `tests/api/`
  needing one, `tests/revisions.py` reading the chain from Alembic.

And three places where health goes further than either, each recorded on its
own page:

- the migration hook refuses an irreversible revision, as `media`'s does
  (`2026-12-14-the-hook-refuses-irreversible-revisions.md`);
- CI runs the full suite on every pull request
  (`2026-12-14-ci-runs-the-full-suite.md`);
- the hook's tests run a sandboxed copy rather than the script in place, so
  they never source the developer's `.env` (`docs/testing.md`), and the
  `added` arm is tested against a real git history rather than by reading the
  script's text.

Rejected:

- **Starting from `media`** — see above.
- **Starting from nothing.**
