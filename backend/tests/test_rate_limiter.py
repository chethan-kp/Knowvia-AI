import pytest

from fastapi import HTTPException

from app.core import rate_limiter


@pytest.fixture
def fake_clock(monkeypatch):

    # Clear previous test data.
    rate_limiter._requests.clear()

    clock = {"now": 1000.0}

    monkeypatch.setattr(
        rate_limiter,
        "monotonic",
        lambda: clock["now"]
    )

    yield clock

    rate_limiter._requests.clear()


def test_requests_within_limit_are_allowed(fake_clock):

    for _ in range(3):
        rate_limiter.enforce_rate_limit(
            identifier="test-user",
            limit=3,
            window_seconds=60
        )

    assert len(rate_limiter._requests["test-user"]) == 3


def test_exceeding_limit_returns_429(fake_clock):

    rate_limiter.enforce_rate_limit(
        identifier="limited-user",
        limit=2,
        window_seconds=60
    )

    rate_limiter.enforce_rate_limit(
        identifier="limited-user",
        limit=2,
        window_seconds=60
    )

    with pytest.raises(HTTPException) as error:

        rate_limiter.enforce_rate_limit(
            identifier="limited-user",
            limit=2,
            window_seconds=60
        )

    assert error.value.status_code == 429
    assert error.value.detail == (
        "Too many chatbot requests. Please try again later."
    )

    assert "Retry-After" in error.value.headers


def test_rate_limit_resets_after_window(fake_clock):

    rate_limiter.enforce_rate_limit(
        identifier="reset-user",
        limit=1,
        window_seconds=60
    )

    # Move the test clock beyond the 60-second window.
    fake_clock["now"] += 61

    rate_limiter.enforce_rate_limit(
        identifier="reset-user",
        limit=1,
        window_seconds=60
    )

    assert len(rate_limiter._requests["reset-user"]) == 1


def test_different_users_have_separate_limits(fake_clock):

    rate_limiter.enforce_rate_limit(
        identifier="user-one",
        limit=1,
        window_seconds=60
    )

    # Another identifier has its own independent limit.
    rate_limiter.enforce_rate_limit(
        identifier="user-two",
        limit=1,
        window_seconds=60
    )

    with pytest.raises(HTTPException):

        rate_limiter.enforce_rate_limit(
            identifier="user-one",
            limit=1,
            window_seconds=60
        )