"""Fixtures for anything that touches PostgreSQL. `art`'s, with health's names.

The schema is built with `Base.metadata.create_all`, NOT by running Alembic.
`tests/test_migrations_build_the_schema.py` covers the other side, by running
the real `alembic upgrade head` against a scratch database and comparing the
result with the models. Neither is optional. There are no models yet, so
today the run's database is empty; the fixtures exist so the first module's
tests have the shape every other app's have.

The run builds into a database of its own, `health_test_<epoch>_<hex>`,
created here and dropped when the run ends (`tests/databases.py`), so two runs
- two worktrees, two sessions - never share one. The name is never fixed and
never read from `.env`.

Isolation is an outer transaction rolled back at teardown, with the session
joined to it via savepoints so that code under test may call `commit()`
without destroying the fixture rows around it.
"""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# `models` is imported for the side effect of registering every model on
# Base.metadata before create_all runs; without it the test schema is empty.
from app import models  # noqa: F401
from app.database import Base


@pytest.fixture(scope="session")
def test_engine(test_databases):
    with test_databases.scratch() as name:
        engine = create_engine(test_databases.server_url(name))
        Base.metadata.create_all(engine)
        yield engine
        engine.dispose()


@pytest.fixture
def db(test_engine):
    """A session whose every write is rolled back when the test ends.

    `join_transaction_mode="create_savepoint"` is load-bearing: without it a
    `rollback()` inside the code under test unwinds this outer transaction as
    well, and the fixture rows vanish mid-test with nothing to say why.
    """
    connection = test_engine.connect()
    transaction = connection.begin()
    Session = sessionmaker(bind=connection, join_transaction_mode="create_savepoint")
    session = Session()
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(db):
    """A TestClient whose requests use the test's own rolled-back session.

    `raise_server_exceptions=False` so an exception becomes the response a
    caller would see, and a test asserts that status.
    """
    from fastapi.testclient import TestClient

    from app.database import get_db
    from app.main import create_app

    app = create_app()

    def request_session():
        """Hand out the test's session, and clean up after a refused request,
        which would otherwise fail the NEXT request with an unrelated 500."""
        try:
            yield db
        finally:
            if not db.is_active:
                db.rollback()

    app.dependency_overrides[get_db] = request_session
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
    app.dependency_overrides.clear()
