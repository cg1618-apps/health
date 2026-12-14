"""The migration chain must build from nothing.

The media tracker ran for 145 revisions with a chain that could not: its
initial revision aborted its transaction on an empty database and rolled back
to zero tables, unnoticed because the test fixtures built their schema with
create_all and never ran Alembic. This test is what makes that impossible here,
and it is written before there is a single table to build.

The generic guards only. A revision-specific test - one that exercises what a
particular revision does to existing data - goes here beside them, in the same
branch as its revision.
"""

from sqlalchemy import create_engine, inspect, text

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext

# `models` is imported for its side effect of registering every table on
# Base.metadata. Without it the comparisons below run against an empty
# metadata and pass vacuously - or pass only because some other test module
# happened to import the models first.
from app import models  # noqa: F401
from app.database import Base
from tests.revisions import head_revision, run_alembic

# Every test here takes `scratch_database` (tests/conftest.py): an empty
# database under a name of its own, dropped afterwards, so two runs never
# build into the same one.


def test_upgrade_head_runs_against_an_empty_database(scratch_database):
    result = run_alembic(scratch_database, "upgrade", "head")
    assert result.returncode == 0, result.stderr

    # A return code on its own says nothing about WHERE the run landed. With
    # 0001_baseline empty, a run that ignored DATABASE_URL and stamped the
    # developer's real `health` database would exit 0 and this test would
    # stay green. Reading the scratch database back is what pins it.
    engine = create_engine(scratch_database)
    with engine.connect() as conn:
        stamped = conn.execute(text("SELECT version_num FROM alembic_version")).scalar()
        assert stamped == head_revision()

        # Bites from the first real revision onwards: a revision that
        # declares a model without creating its table fails here.
        tables = set(inspect(conn).get_table_names())
        assert tables >= set(Base.metadata.tables), set(Base.metadata.tables) - tables
    engine.dispose()


def test_there_is_exactly_one_head():
    # `heads` reads the revision files and never connects, so the URL is moot.
    result = run_alembic("postgresql://unused/unused", "heads")
    assert result.returncode == 0, result.stderr
    lines = [line for line in result.stdout.splitlines() if line.strip()]
    assert len(lines) == 1, result.stdout
    # The command's answer must agree with the revision files' own. Both are
    # Alembic's, so this is not much of a cross-check - but asserting a
    # literal id here is what made every future migration fail this test.
    assert head_revision() in lines[0], result.stdout


def test_the_migrated_schema_matches_the_models(scratch_database):
    """The migrations and the models must describe the same database.

    The two are written by hand and separately - a migration may not import
    from `app.models` - so nothing but this makes them agree. The table-name
    check above passes a forgotten index, column or foreign key straight
    through; `tests/api/conftest.py` builds with `create_all` and never runs
    the migrations at all. `food`'s test, adopted through `art`.
    """
    result = run_alembic(scratch_database, "upgrade", "head")
    assert result.returncode == 0, result.stderr

    engine = create_engine(scratch_database)
    with engine.connect() as conn:
        differences = compare_metadata(MigrationContext.configure(conn), Base.metadata)
    engine.dispose()

    assert differences == [], differences
