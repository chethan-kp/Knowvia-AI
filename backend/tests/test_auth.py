def test_user_registration_success(client):

    response = client.post(
        "/auth/register",
        json={
            "full_name": "Test User",
            "email": "test@example.com",
            "password": "TestPass123"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["full_name"] == "Test User"
    assert data["email"] == "test@example.com"
    assert data["is_active"] is True

    # Password hash must never be exposed.
    assert "password_hash" not in data


def test_duplicate_registration(client):

    user_data = {
        "full_name": "Test User",
        "email": "duplicate@example.com",
        "password": "TestPass123"
    }

    first_response = client.post(
        "/auth/register",
        json=user_data
    )

    second_response = client.post(
        "/auth/register",
        json=user_data
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_registration_with_short_password(client):

    response = client.post(
        "/auth/register",
        json={
            "full_name": "Test User",
            "email": "short@example.com",
            "password": "123"
        }
    )

    assert response.status_code == 422


def test_login_success(client):

    client.post(
        "/auth/register",
        json={
            "full_name": "Login User",
            "email": "login@example.com",
            "password": "TestPass123"
        }
    )

    response = client.post(
        "/auth/login",
        json={
            "email": "login@example.com",
            "password": "TestPass123"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data
    assert data["token_type"] == "bearer"

    # Verify the token can access the protected profile.
    profile_response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {data['access_token']}"
        }
    )

    assert profile_response.status_code == 200
    assert profile_response.json()["email"] == "login@example.com"


def test_login_with_wrong_password(client):

    client.post(
        "/auth/register",
        json={
            "full_name": "Wrong Password User",
            "email": "wrong@example.com",
            "password": "TestPass123"
        }
    )

    response = client.post(
        "/auth/login",
        json={
            "email": "wrong@example.com",
            "password": "WrongPass123"
        }
    )

    assert response.status_code == 401


def test_profile_without_token(client):

    response = client.get("/auth/me")

    assert response.status_code == 401
    # ==========================================
# Health, home and database utility tests
# ==========================================

import importlib

from app.db.session import get_db
from app.main import app as fastapi_app


def test_home_endpoint(client):

    response = client.get("/")

    assert response.status_code == 200

    data = response.json()

    assert data["message"] == "Welcome to Knowvia AI!"
    assert data["status"] == "Backend is running successfully"


def test_health_endpoint(client):

    response = client.get("/health")

    assert response.status_code == 200

    assert response.json() == {
        "status": "healthy",
        "application": "Knowvia AI"
    }


def test_database_health_success(client):

    response = client.get("/health/database")

    assert response.status_code == 200

    assert response.json() == {
        "status": "healthy",
        "database": "connected"
    }


def test_database_health_failure(client):

    previous_override = fastapi_app.dependency_overrides[get_db]

    class BrokenDatabase:

        def execute(self, statement):
            raise RuntimeError("Database connection failed")

    def override_broken_database():
        yield BrokenDatabase()

    fastapi_app.dependency_overrides[get_db] = (
        override_broken_database
    )

    try:
        response = client.get("/health/database")

        assert response.status_code == 503
        assert response.json()["detail"] == "Database unavailable"

    finally:
        fastapi_app.dependency_overrides[get_db] = previous_override


def test_database_session_closes(monkeypatch):

    session_module = importlib.import_module(
        "app.db.session"
    )

    class FakeSession:

        def __init__(self):
            self.closed = False

        def close(self):
            self.closed = True

    fake_session = FakeSession()

    monkeypatch.setattr(
        session_module,
        "SessionLocal",
        lambda: fake_session
    )

    db_generator = session_module.get_db()

    db = next(db_generator)

    assert db is fake_session
    assert fake_session.closed is False

    db_generator.close()

    assert fake_session.closed is True


def test_init_db_creates_tables(monkeypatch):

    init_db_module = importlib.import_module(
        "app.db.init_db"
    )

    captured = {}

    def fake_create_all(bind):
        captured["bind"] = bind

    monkeypatch.setattr(
        init_db_module.Base.metadata,
        "create_all",
        fake_create_all
    )

    init_db_module.create_tables()

    assert captured["bind"] is init_db_module.engine