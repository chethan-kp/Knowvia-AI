from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.core.tokens import create_access_token
from app.core import rate_limiter
from app.models import User


def test_expired_token_cannot_access_profile(client):

    token = create_access_token(
        subject="00000000-0000-0000-0000-000000000001",
        expires_delta=timedelta(seconds=-1)
    )

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == (
        "Invalid or expired access token"
    )


def test_malformed_token_cannot_access_profile(client):

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": "Bearer invalid-token"
        }
    )

    assert response.status_code == 401


def test_inactive_user_cannot_access_profile(client, test_engine):

    registration = client.post(
        "/auth/register",
        json={
            "full_name": "Inactive User",
            "email": "inactiveuser@example.com",
            "password": "TestPass123"
        }
    )

    assert registration.status_code == 201

    user_id = registration.json()["id"]

    token = create_access_token(subject=user_id)

    # Deactivate this user in the isolated test database.
    TestingSessionLocal = sessionmaker(bind=test_engine)

    with TestingSessionLocal() as db:

        user = db.scalar(
            select(User).where(User.email == "inactiveuser@example.com")
        )

        assert user is not None

        user.is_active = False
        db.commit()

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == (
        "User not found or inactive"
    )


def test_login_rate_limit_blocks_eleventh_attempt(client, monkeypatch):

    # Use a fixed clock so the test does not depend on real waiting.
    monkeypatch.setattr(
        rate_limiter,
        "monotonic",
        lambda: 1000.0
    )

    rate_limiter._requests.clear()

    try:

        for attempt in range(10):

            response = client.post(
                "/auth/login",
                json={
                    "email": "missing@example.com",
                    "password": "WrongPassword123"
                }
            )

            assert response.status_code == 401, (
                f"Attempt {attempt + 1} unexpectedly failed: "
                f"{response.text}"
            )

        blocked_response = client.post(
            "/auth/login",
            json={
                "email": "missing@example.com",
                "password": "WrongPassword123"
            }
        )

        assert blocked_response.status_code == 429
        assert "Retry-After" in blocked_response.headers

    finally:
        rate_limiter._requests.clear()