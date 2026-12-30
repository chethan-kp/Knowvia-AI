from pathlib import Path

from sqlalchemy.orm import sessionmaker

from app.core.tokens import create_access_token
from app.core import widget_cors
from app.api.routes import widget_assets


def create_test_widget(client, email):

    registration = client.post(
        "/auth/register",
        json={
            "full_name": "CORS Test User",
            "email": email,
            "password": "TestPass123"
        }
    )

    assert registration.status_code == 201

    token = create_access_token(
        subject=registration.json()["id"]
    )

    headers = {
        "Authorization": f"Bearer {token}"
    }

    business = client.post(
        "/businesses/",
        headers=headers,
        json={"name": "CORS Test Business"}
    )

    assert business.status_code == 201

    business_id = business.json()["id"]

    widget = client.post(
        f"/businesses/{business_id}/widget/",
        headers=headers,
        json={"allowed_domains": ["example.com"]}
    )

    assert widget.status_code == 201

    return widget.json()["id"]


def connect_middleware_to_test_db(
    test_engine,
    monkeypatch
):
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine
    )

    monkeypatch.setattr(
        widget_cors,
        "SessionLocal",
        TestingSessionLocal
    )


# -----------------------------------
# Widget JavaScript delivery tests
# -----------------------------------

def test_widget_script_served_successfully(client, monkeypatch, tmp_path):

    script_file = tmp_path / "knowvia-widget.js"

    script_file.write_text(
        "console.log('Knowvia widget loaded');",
        encoding="utf-8"
    )

    monkeypatch.setattr(
        widget_assets,
        "WIDGET_FILE",
        script_file
    )

    response = client.get("/widget.js")

    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]
    assert response.headers["cache-control"] == "no-cache"

    assert "Knowvia widget loaded" in response.text


def test_widget_script_missing_returns_404(
    client,
    monkeypatch,
    tmp_path
):

    missing_file = tmp_path / "missing-widget.js"

    monkeypatch.setattr(
        widget_assets,
        "WIDGET_FILE",
        missing_file
    )

    response = client.get("/widget.js")

    assert response.status_code == 404

    assert "Widget script not found" in response.json()["detail"]


# -----------------------------------
# Origin validation tests
# -----------------------------------

def test_allowed_widget_origin():

    result = widget_cors.is_allowed_widget_origin(
        "https://example.com",
        ["example.com"]
    )

    assert result is True


def test_reject_unauthorized_widget_origin():

    result = widget_cors.is_allowed_widget_origin(
        "https://attacker.example.com",
        ["example.com"]
    )

    assert result is False


# -----------------------------------
# Dashboard CORS tests
# -----------------------------------

def test_dashboard_preflight_allowed(client):

    response = client.options(
        "/auth/me",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization"
        }
    )

    assert response.status_code == 204

    assert response.headers["access-control-allow-origin"] == (
        "http://localhost:5173"
    )

    assert "Authorization" in response.headers[
        "access-control-allow-headers"
    ]


def test_dashboard_preflight_rejects_unknown_origin(client):

    response = client.options(
        "/auth/me",
        headers={
            "Origin": "https://attacker.example.com",
            "Access-Control-Request-Method": "GET"
        }
    )

    assert response.status_code == 403


# -----------------------------------
# Public widget CORS tests
# -----------------------------------

def test_public_widget_preflight_allowed(
    client,
    test_engine,
    monkeypatch
):

    connect_middleware_to_test_db(
        test_engine,
        monkeypatch
    )

    widget_id = create_test_widget(
        client,
        "corsallowed@example.com"
    )

    response = client.options(
        f"/public/widgets/{widget_id}/chat",
        headers={
            "Origin": "https://example.com",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type"
        }
    )

    assert response.status_code == 204

    assert response.headers["access-control-allow-origin"] == (
        "https://example.com"
    )

    assert "POST" in response.headers[
        "access-control-allow-methods"
    ]


def test_public_widget_preflight_rejects_unknown_origin(
    client,
    test_engine,
    monkeypatch
):

    connect_middleware_to_test_db(
        test_engine,
        monkeypatch
    )

    widget_id = create_test_widget(
        client,
        "corsblocked@example.com"
    )

    response = client.options(
        f"/public/widgets/{widget_id}/chat",
        headers={
            "Origin": "https://attacker.com",
            "Access-Control-Request-Method": "POST"
        }
    )

    assert response.status_code == 403


def test_public_widget_preflight_rejects_unknown_widget(
    client,
    test_engine,
    monkeypatch
):

    connect_middleware_to_test_db(
        test_engine,
        monkeypatch
    )

    response = client.options(
        "/public/widgets/00000000-0000-0000-0000-000000000001/chat",
        headers={
            "Origin": "https://example.com",
            "Access-Control-Request-Method": "POST"
        }
    )

    assert response.status_code == 404
    # ==========================================
# Additional CORS edge-case tests
# ==========================================

import pytest

from app.api.routes import public_widgets


@pytest.mark.parametrize(
    "origin",
    [
        None,
        "",
        "ftp://example.com",
        "https://user@example.com",
        "https://example.com/path",
        "https://example.com?key=value",
        "https://example.com#section",
        "https://example.com:invalid"
    ]
)
def test_reject_invalid_widget_origins(origin):

    result = widget_cors.is_allowed_widget_origin(
        origin,
        ["example.com"]
    )

    assert result is False


def test_widget_origin_case_and_trailing_dot():

    result = widget_cors.is_allowed_widget_origin(
        "https://EXAMPLE.COM.",
        ["example.com."]
    )

    assert result is True


def test_dashboard_actual_response_has_cors_headers(client):

    response = client.get(
        "/health",
        headers={
            "Origin": "http://localhost:5173"
        }
    )

    assert response.status_code == 200

    assert response.headers["access-control-allow-origin"] == (
        "http://localhost:5173"
    )

    assert response.headers["access-control-allow-credentials"] == "true"


def test_public_widget_actual_response_has_cors_headers(
    client,
    test_engine,
    monkeypatch
):

    connect_middleware_to_test_db(
        test_engine,
        monkeypatch
    )

    widget_id = create_test_widget(
        client,
        "corsactualresponse@example.com"
    )

    monkeypatch.setattr(
        public_widgets,
        "answer_business_question",
        lambda **kwargs: {
            "answer": "Knowvia AI test response.",
            "sources": []
        }
    )

    response = client.post(
        f"/public/widgets/{widget_id}/chat",
        headers={
            "Origin": "https://example.com"
        },
        json={
            "visitor_id": "visitor_cors_01",
            "question": "What is Knowvia AI?"
        }
    )

    assert response.status_code == 200

    assert response.headers["access-control-allow-origin"] == (
        "https://example.com"
    )

    assert "POST" in response.headers[
        "access-control-allow-methods"
    ]