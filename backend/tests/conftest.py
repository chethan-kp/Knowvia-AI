import sys
from pathlib import Path

import pytest

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from fastapi.testclient import TestClient


# Make the backend folder importable during testing.
BACKEND_DIR = Path(__file__).resolve().parents[1]

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


from app.db.base import Base
from app.db.session import get_db
from app.main import app as fastapi_app
import app.models as models


@pytest.fixture
def test_engine():

    # Create an isolated in-memory SQLite database.
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    # Enable SQLite foreign key enforcement.
    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    # Create application tables.
    Base.metadata.create_all(bind=engine)

    yield engine

    # Clean up test database.
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def client(test_engine):

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine
    )

    # Provide a database session connected to the test database.
    def override_get_db():

        db = TestingSessionLocal()

        try:
            yield db
        finally:
            db.close()

    # Override the application's real database dependency.
    fastapi_app.dependency_overrides[get_db] = override_get_db

    with TestClient(fastapi_app) as test_client:
        yield test_client

    # Restore original dependencies.
    fastapi_app.dependency_overrides.clear()