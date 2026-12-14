# Data model

**There are no tables yet.** The modules — body measurements and exercise —
wait for their own design pass (`to-do-next.md`), and each brings its tables,
constraints and migration with it, documented here.

## The migration chain

Alembic, one head. The chain starts at `0001_baseline`, which is deliberately
empty: it exists so the from-zero test
(`tests/test_migrations_build_the_schema.py`) and the release round trip
(`tests/test_migration_round_trip.py`) are meaningful from the first commit
rather than from whenever someone remembers to add them. After `upgrade head`
the database holds `alembic_version` alone, stamped `0001_baseline`.

- **Revision files are named `<id>_<slug>.py` with a readable id**, the shape
  `art`'s and `travel`'s chains use (`0001_baseline`), so the order of the
  chain reads off the directory listing.
- **A revision that cannot be reversed without inventing data carries the line
  `irreversible = True`**, exactly that, on a line of its own. The platform's
  rollback calls `deploy/migrations downgrade`, which refuses any range holding
  such a revision before reversing anything
  ([deployment-selfhost.md](deployment-selfhost.md)).
- **Models are registered in `app/models/__init__.py`.** `alembic/env.py` and
  the migration tests import it so that `Base.metadata` holds every table; a
  model missing there is a table autogenerate decides to drop.
