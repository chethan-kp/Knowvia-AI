from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.core.config import settings
from app.core.tokens import (
    create_access_token,
    decode_access_token
)


def test_valid_access_token():

    token = create_access_token(
        subject="test-user-123"
    )

    payload = decode_access_token(token)

    assert payload["sub"] == "test-user-123"
    assert "iat" in payload
    assert "exp" in payload


def test_expired_access_token():

    token = create_access_token(
        subject="test-user-123",
        expires_delta=timedelta(seconds=-1)
    )

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)


def test_invalid_token_signature():

    token = jwt.encode(
        {
            "sub": "test-user-123",
            "iat": datetime.now(timezone.utc),
            "exp": datetime.now(timezone.utc) + timedelta(minutes=10)
        },
        "incorrect-test-secret-key-with-at-least-32-bytes",
        algorithm=settings.jwt_algorithm
    )

    with pytest.raises(jwt.InvalidSignatureError):
        decode_access_token(token)


def test_token_missing_expiration_claim():

    token = jwt.encode(
        {
            "sub": "test-user-123",
            "iat": datetime.now(timezone.utc)
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm
    )

    with pytest.raises(jwt.MissingRequiredClaimError):
        decode_access_token(token)


def test_token_with_future_issued_at():

    future_time = datetime.now(timezone.utc) + timedelta(minutes=10)

    token = jwt.encode(
        {
            "sub": "test-user-123",
            "iat": future_time,
            "exp": future_time + timedelta(minutes=10)
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm
    )

    with pytest.raises(jwt.ImmatureSignatureError):
        decode_access_token(token)