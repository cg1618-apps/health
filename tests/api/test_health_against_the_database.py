"""The health probe against a real database, both ways round.

`tests/unit/test_health.py` replaces both reads with stubs to pin the
decision; this runs the real reads. The migrated database must answer 200 -
the case the deploy pipeline waits for - and an unmigrated one 503, which is
the mirror that proves the 200 came from the revision comparison and not from
a probe that cannot fail.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import get_db
from app.main import create_app
from app.routers import health
from tests.revisions import run_alembic


def probe(database_url: str):
    engine = create_engine(database_url)
    app = create_app()

    def session():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_db] = session
    try:
        return TestClient(app).get("/api/health")
    finally:
        engine.dispose()


@pytest.fixture(autouse=True)
def real_expected_revision():
    health.expected_revision.cache_clear()
    yield
    health.expected_revision.cache_clear()


def test_a_database_at_head_is_healthy(scratch_database):
    result = run_alembic(scratch_database, "upgrade", "head")
    assert result.returncode == 0, result.stderr
    response = probe(scratch_database)
    assert response.status_code == 200, response.text
    assert response.json() == {"status": "ok"}


def test_a_database_never_migrated_is_unavailable(scratch_database):
    response = probe(scratch_database)
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable"}


def test_a_database_downgraded_below_head_is_unavailable(scratch_database):
    # The table exists and is empty - what `downgrade base` leaves behind.
    assert run_alembic(scratch_database, "upgrade", "head").returncode == 0
    assert run_alembic(scratch_database, "downgrade", "base").returncode == 0
    assert probe(scratch_database).status_code == 503
