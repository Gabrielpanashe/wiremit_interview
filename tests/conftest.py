import os
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parent.parent

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
if not TEST_DATABASE_URL:
    raise RuntimeError(
        "TEST_DATABASE_URL is not set. Example: "
        "postgresql+psycopg://wiremit:change_me@localhost:5433/wiremit_test"
    )

# Safety check: the setup below drops the whole schema, so it must never run
# against the demo database.
database_name = make_url(TEST_DATABASE_URL).database or ""
if not database_name.endswith("_test"):
    raise RuntimeError(
        f"Refusing to run tests: database '{database_name}' does not end with '_test'"
    )

# Must be set before importing the app, because app.database requires DATABASE_URL.
# (If it is already set, the tests still never use it: get_db is overridden below.)
os.environ.setdefault("DATABASE_URL", TEST_DATABASE_URL)

from fastapi.testclient import TestClient  # noqa: E402

from app.database import get_db  # noqa: E402
from app.main import app  # noqa: E402

test_engine = create_engine(TEST_DATABASE_URL)
TestSessionLocal = sessionmaker(bind=test_engine, autoflush=False)


@pytest.fixture(scope="session", autouse=True)
def reset_test_database():
    """Rebuild the test database from the real SQL files, once per test run.

    This also proves in CI that the sample data passes every constraint.
    """
    schema_sql = (PROJECT_ROOT / "schema.sql").read_text(encoding="utf-8")
    sample_sql = (PROJECT_ROOT / "sample_data.sql").read_text(encoding="utf-8")
    with test_engine.begin() as conn:
        conn.exec_driver_sql("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
        conn.exec_driver_sql(schema_sql)
        conn.exec_driver_sql(sample_sql)


def override_get_db():
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def client():
    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()
