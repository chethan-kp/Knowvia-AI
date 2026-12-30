from app.core.tokens import create_access_token
from app.api.routes import conversations as conversation_routes


def create_test_user(client, email):

    response = client.post(
        "/auth/register",
        json={
            "full_name": "Analytics Test User",
            "email": email,
            "password": "TestPass123"
        }
    )

    assert response.status_code == 201

    token = create_access_token(
        subject=response.json()["id"]
    )

    return {
        "Authorization": f"Bearer {token}"
    }


def create_business(client, headers, name):

    response = client.post(
        "/businesses/",
        headers=headers,
        json={"name": name}
    )

    assert response.status_code == 201

    return response.json()["id"]


def test_empty_analytics(client):

    headers = create_test_user(
        client,
        "emptyanalytics@example.com"
    )

    response = client.get(
        "/analytics/overview",
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["businesses"]["total"] == 0
    assert data["businesses"]["active"] == 0
    assert data["businesses"]["inactive"] == 0

    assert data["knowledge"]["total"] == 0
    assert data["conversations"]["total"] == 0
    assert data["messages"]["total"] == 0

    assert len(data["daily_activity"]) == 7
    assert data["popular_questions"] == []


def test_analytics_account_data_and_ownership(client, monkeypatch):

    owner_headers = create_test_user(
        client,
        "analyticsowner@example.com"
    )

    other_headers = create_test_user(
        client,
        "analyticsother@example.com"
    )

    # Create two businesses for the first user.
    business_id = create_business(
        client,
        owner_headers,
        "Analytics Company"
    )

    inactive_business_id = create_business(
        client,
        owner_headers,
        "Inactive Company"
    )

    # Deactivate the second business.
    delete_response = client.delete(
        f"/businesses/{inactive_business_id}",
        headers=owner_headers
    )

    assert delete_response.status_code == 200

    # Add a pending website source.
    source_response = client.post(
        f"/businesses/{business_id}/knowledge-sources/",
        headers=owner_headers,
        json={"source_url": "https://example.com"}
    )

    assert source_response.status_code == 201

    # Create a dashboard conversation.
    conversation_response = client.post(
        f"/businesses/{business_id}/conversations/",
        headers=owner_headers,
        json={"title": "Analytics product question"}
    )

    assert conversation_response.status_code == 201

    conversation_id = conversation_response.json()["id"]

    # Mock AI response to avoid external service calls.
    def fake_answer(business_id, question):
        return {
            "answer": "This is a test AI response.",
            "sources": []
        }

    monkeypatch.setattr(
        conversation_routes,
        "answer_business_question",
        fake_answer
    )

    message_response = client.post(
        f"/businesses/{business_id}/conversations/{conversation_id}/messages",
        headers=owner_headers,
        json={"question": "What products are available?"}
    )

    assert message_response.status_code == 200

    # Create unrelated data for another user.
    create_business(
        client,
        other_headers,
        "Other User Company"
    )

    # Retrieve first user's analytics.
    response = client.get(
        "/analytics/overview",
        headers=owner_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["businesses"]["total"] == 2
    assert data["businesses"]["active"] == 1
    assert data["businesses"]["inactive"] == 1

    assert data["knowledge"]["total"] == 1
    assert data["knowledge"]["websites"] == 1
    assert data["knowledge"]["documents"] == 0
    assert data["knowledge"]["pending"] == 1

    assert data["conversations"]["total"] == 1
    assert data["conversations"]["dashboard"] == 1
    assert data["conversations"]["visitor"] == 0

    assert data["messages"]["total"] == 2
    assert data["messages"]["user"] == 1
    assert data["messages"]["assistant"] == 1

    assert len(data["daily_activity"]) == 7

    assert data["popular_questions"][0]["question"] == (
        "Analytics product question"
    )


def test_analytics_requires_authentication(client):

    response = client.get("/analytics/overview")

    assert response.status_code == 401