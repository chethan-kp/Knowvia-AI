from app.core.tokens import create_access_token
from app.api.routes import public_widgets as public_widget_routes


def create_test_widget(client, email):

    # Register a user.
    register_response = client.post(
        "/auth/register",
        json={
            "full_name": "Public Widget Test User",
            "email": email,
            "password": "TestPass123"
        }
    )

    assert register_response.status_code == 201

    token = create_access_token(
        subject=register_response.json()["id"]
    )

    headers = {
        "Authorization": f"Bearer {token}"
    }

    # Create a business.
    business_response = client.post(
        "/businesses/",
        headers=headers,
        json={"name": "Public Widget Test Business"}
    )

    assert business_response.status_code == 201

    business_id = business_response.json()["id"]

    # Create a widget authorized for example.com.
    widget_response = client.post(
        f"/businesses/{business_id}/widget/",
        headers=headers,
        json={
            "allowed_domains": ["example.com"]
        }
    )

    assert widget_response.status_code == 201

    widget_id = widget_response.json()["id"]

    return headers, business_id, widget_id


def send_public_message(
    client,
    widget_id,
    visitor_id="visitor_001",
    question="What products are available?",
    origin="https://example.com",
    conversation_id=None
):

    payload = {
        "visitor_id": visitor_id,
        "question": question
    }

    if conversation_id is not None:
        payload["conversation_id"] = conversation_id

    request_headers = {}

    if origin is not None:
        request_headers["Origin"] = origin

    return client.post(
        f"/public/widgets/{widget_id}/chat",
        headers=request_headers,
        json=payload
    )


def mock_successful_ai(monkeypatch):

    def fake_answer(business_id, question):
        return {
            "answer": "We offer books and stationery.",
            "sources": []
        }

    monkeypatch.setattr(
        public_widget_routes,
        "answer_business_question",
        fake_answer
    )


def test_public_widget_chat_success(client, monkeypatch):

    _, _, widget_id = create_test_widget(
        client,
        "publicsuccess@example.com"
    )

    mock_successful_ai(monkeypatch)

    response = send_public_message(
        client,
        widget_id
    )

    assert response.status_code == 200

    data = response.json()

    assert data["visitor_id"] == "visitor_001"
    assert data["answer"] == "We offer books and stationery."
    assert data["conversation_id"]
    assert data["sources"] == []


def test_public_widget_reuses_visitor_conversation(client, monkeypatch):

    _, _, widget_id = create_test_widget(
        client,
        "publicreuse@example.com"
    )

    mock_successful_ai(monkeypatch)

    first_response = send_public_message(
        client,
        widget_id
    )

    assert first_response.status_code == 200

    conversation_id = first_response.json()["conversation_id"]

    second_response = send_public_message(
        client,
        widget_id,
        visitor_id="visitor_001",
        question="Do you have notebooks?",
        conversation_id=conversation_id
    )

    assert second_response.status_code == 200

    assert second_response.json()["conversation_id"] == conversation_id
    assert second_response.json()["visitor_id"] == "visitor_001"


def test_public_widget_rejects_missing_origin(client):

    _, _, widget_id = create_test_widget(
        client,
        "publicmissingorigin@example.com"
    )

    response = send_public_message(
        client,
        widget_id,
        origin=None
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Missing website origin"


def test_public_widget_rejects_unauthorized_origin(client):

    _, _, widget_id = create_test_widget(
        client,
        "publicbadorigin@example.com"
    )

    response = send_public_message(
        client,
        widget_id,
        origin="https://attacker.com"
    )

    assert response.status_code == 403


def test_public_widget_rejects_origin_with_path(client):

    _, _, widget_id = create_test_widget(
        client,
        "publicpathorigin@example.com"
    )

    response = send_public_message(
        client,
        widget_id,
        origin="https://example.com/attacker"
    )

    assert response.status_code == 403


def test_public_widget_rejects_wrong_visitor_id(client, monkeypatch):

    _, _, widget_id = create_test_widget(
        client,
        "publicvisitor@example.com"
    )

    mock_successful_ai(monkeypatch)

    first_response = send_public_message(
        client,
        widget_id,
        visitor_id="visitor_owner"
    )

    assert first_response.status_code == 200

    conversation_id = first_response.json()["conversation_id"]

    # Another visitor attempts to reuse the conversation.
    second_response = send_public_message(
        client,
        widget_id,
        visitor_id="visitor_other",
        conversation_id=conversation_id
    )

    assert second_response.status_code == 404


def test_inactive_widget_rejects_public_chat(client):

    headers, business_id, widget_id = create_test_widget(
        client,
        "publicinactive@example.com"
    )

    update_response = client.patch(
        f"/businesses/{business_id}/widget/",
        headers=headers,
        json={"is_active": False}
    )

    assert update_response.status_code == 200

    response = send_public_message(
        client,
        widget_id
    )

    assert response.status_code == 404


def test_public_widget_rejects_invalid_visitor_id(client):

    _, _, widget_id = create_test_widget(
        client,
        "publicinvalidvisitor@example.com"
    )

    response = send_public_message(
        client,
        widget_id,
        visitor_id="bad"
    )

    assert response.status_code == 422


def test_public_widget_rejects_empty_question(client):

    _, _, widget_id = create_test_widget(
        client,
        "publicemptyquestion@example.com"
    )

    response = send_public_message(
        client,
        widget_id,
        question="   "
    )

    assert response.status_code == 422


def test_public_widget_ai_failure(client, monkeypatch):

    _, _, widget_id = create_test_widget(
        client,
        "publicaifailure@example.com"
    )

    def fake_failed_answer(business_id, question):
        raise RuntimeError("Simulated AI failure")

    monkeypatch.setattr(
        public_widget_routes,
        "answer_business_question",
        fake_failed_answer
    )

    response = send_public_message(
        client,
        widget_id
    )

    assert response.status_code == 502

    assert response.json()["detail"] == (
        "Unable to process the widget chat message"
    )


def test_public_widget_rate_limit(client, monkeypatch):

    _, _, widget_id = create_test_widget(
        client,
        "publicratelimit@example.com"
    )

    mock_successful_ai(monkeypatch)

    # The API allows 10 requests per minute per widget and client.
    for request_number in range(10):

        response = send_public_message(
            client,
            widget_id,
            visitor_id="visitor_limit",
            question=f"Test question number {request_number}"
        )

        assert response.status_code == 200

    # The 11th request should be rate limited.
    blocked_response = send_public_message(
        client,
        widget_id,
        visitor_id="visitor_limit",
        question="This request should be blocked"
    )

    assert blocked_response.status_code == 429