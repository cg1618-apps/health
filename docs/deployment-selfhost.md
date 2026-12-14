# Deployment, and getting back from a bad one

**What this is for.** What a release of `health` does to the box, and what your
options are when one fails. `bin/rollback` points an operator at the app's
deploy notes when it freezes, so this is written to be read under pressure:
**the section that matters is [When the rollback freezes](#when-the-rollback-freezes)**.

The platform owns the pipeline and documents it in `cg1618-apps/platform`
(`docs/registry.md`, `docs/shared-stack.md`). This page holds only what is
specific to this app.

## What a release does

`main` moves by pull request, `.github/workflows/deploy.yml` calls the
platform's reusable workflow with `app: health`, and `bin/deploy` puts the
image on the box as `health-app:local`, listening on 8004 behind the
`health-app` network alias. Two things then happen that matter here:

1. **`entrypoint.sh` runs `alembic upgrade head` on every container start**,
   then starts uvicorn. A command passed to the container runs instead of both,
   so `docker compose run --entrypoint alembic app downgrade <target>` reverses
   rather than re-running the upgrade.
2. **`/api/health` answers 200 only when the revision the database is stamped
   with matches the head the running image ships** ([api.md](api.md)). A
   half-applied deploy fails this even though pages still serve.

**A release that adds or modifies a revision under `alembic/versions/` waits
for the owner after the merge**, in this repository's `production`
environment; any other release deploys unattended.
`./deploy/migrations added origin/main origin/dev` answers which lane a release
will take before it is opened — any output means gated.

## The migration hook

`deploy/migrations` is how the platform asks this app about its schema. It
must be committed executable (`git ls-tree HEAD -- deploy/migrations` shows
`100755`; CI asserts it) with LF endings (`.gitattributes`). It loads `.env`
from the app root when one exists, and reaches the shared PostgreSQL through
`${PLATFORM_DIR}/docker-compose.prod.yml`.

| Subcommand | Answers |
| --- | --- |
| `current` | the revision `alembic_version` holds, read from the database; `base` when the table does not exist or is empty — every first deploy |
| `added <from> <to>` | the revision files added or modified between two commits, one per line, from git alone — no database, no containers; nothing and exit 0 when there are none. A deleted revision file is not listed |
| `downgrade <target>` | reverses to `<target>` from this app's image — **unless any revision between the head and the target carries the line `irreversible = True`**, in which case it lists them, exits non-zero and reverses nothing |

The marker is checked for every revision on the path Alembic would reverse, not
only the newest, and only the exact line counts. The refusal is `media`'s, and
the reason the hook has a downgrade arm at all: reversing such a revision would
invent data in the shape of what it removed, unattended, in the minute after a
failed deploy.

## When the rollback freezes

`bin/rollback` exits **3** and stops. It has already told you the pre-deploy
dump, the git revision the code was at, and the revision the schema was at.

### `bin/rollback` never restores data

It reverses *schema*, through the hook above, and swaps the image back.
Undoing a dropped table recreates it **empty**, so a migration that dropped
data leaves that data only in the dump. It reverses only the revisions **the
failed release added**; reversing one an earlier release shipped is a hand-run
`./deploy/migrations downgrade <target>`.

### What a downgrade costs in this app

| Revision | Downgrading past it loses |
| --- | --- |
| `0001_baseline` | Nothing. Its `upgrade()` and `downgrade()` are both deliberately empty. |

Each revision that lands adds its row here, in the same change.

### The pre-deploy dump is the way back, and it is not a gentler path

The dump is taken **before** the release, so restoring it discards everything
written since. Health data is entered by hand and cannot be re-entered from
memory, so fix forward is usually right; rolling back is right when the app
cannot serve at all and a fix is not minutes away.

| Option | What it costs |
| --- | --- |
| Let `bin/rollback` downgrade | Whatever the table above says for every revision the release added. |
| Restore the pre-deploy dump | Every write made since the release. |
| Fix forward | Nothing, if you can ship a fix. |

### Where the dumps are

```
~/backups/health/pre-deploy-<timestamp>.dump
~/backups/health/pre-deploy-<timestamp>.dump.revision    # git revision of the code
~/backups/health/pre-deploy-<timestamp>.dump.migration   # revision the DB reported
```

The freeze message prints the same paths — **if they ever disagree with this
page, believe the box.**

## What the database is at

```bash
# on the box, straight from PostgreSQL
docker exec cg1618-db-1 psql -U postgres -d health -tAc \
  "SELECT version_num FROM alembic_version"

# or through this app's own hook, which is what bin/deploy and bin/rollback ask
cd ~/health && PLATFORM_DIR=~/cg1618 ./deploy/migrations current
```

## The shared database is shared

`health` has no database server of its own. It uses the platform's
PostgreSQL — one container, one database per app, in the `cg1618` compose
project. **On the box, use `docker compose stop db`, never `docker compose
down`**: a `down` removes the container every app is using.
