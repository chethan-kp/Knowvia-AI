from app.core.tokens import create_access_token
from app.api.routes import conversations as conversation_routes


def create_test_business(client, email):

    register_response = client.post(
        "/auth/register",
        json={
            "full_name": "Conversation Test User",
            "email": email,
            "password": "TestPass123"
        }
    )

    assert register_response.status_code == 201

    user_id = register_response.json()["id"]

    token = create_access_token(subject=user_id)

    headers = {
        "Authorization": f"Bearer {token}"
    }

    business_response = client.post(
        "/businesses/",
        headers=headers,
        json={"name": "Conversation Test Business"}
    )

    assert business_response.status_code == 201

    return headers, business_response.json()["id"]


def create_test_conversation(
    client,
    headers,
    business_id,
    title=None
):

    payload = {}

    if title is not None:
        payload["title"] = title

    return client.post(
        f"/businesses/{business_id}/conversations/",
        headers=headers,
        json=payload
    )


def test_create_conversation(client):

    headers, business_id = create_test_business(
        client,
        "conversationcreate@example.com"
    )

    response = create_test_conversation(
        client,
        headers,
        business_id,
        "Product Questions"
    )

    assert response.status_code == 201

    data = response.json()

    assert data["business_id"] == business_id
    assert data["title"] == "Product Questions"
    assert data["is_active"] is True


def test_list_own_conversations(client):

    headers, business_id = create_test_business(
        client,
        "conversationlist@example.com"
    )

    create_test_conversation(
        client,
        headers,
        business_id,
        "First Conversation"
    )

    create_test_conversation(
        client,
        headers,
        business_id,
        "Second Conversation"
    )

    response = client.get(
        f"/businesses/{business_id}/conversations/",
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 2

    titles = [
        conversation["title"]
        for conversation in response.json()
    ]

    assert "First Conversation" in titles
    assert "Second Conversation" in titles


def test_get_conversation_details(client):

    headers, business_id = create_test_business(
        client,
        "conversationdetail@example.com"
    )

    create_response = create_test_conversation(
        client,
        headers,
        business_id,
        "My Questions"
    )

    conversation_id = create_response.json()["id"]

    response = client.get(
        f"/businesses/{business_id}/conversations/{conversation_id}",
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == conversation_id
    assert data["title"] == "My Questions"
    assert data["messages"] == []


def test_send_message_and_save_history(client, monkeypatch):

    headers, business_id = create_test_business(
        client,
        "conversationmessage@example.com"
    )

    create_response = create_test_conversation(
        client,
        headers,
        business_id
    )

    conversation_id = create_response.json()["id"]

    def fake_answer(business_id, question):
        return {
            "answer": "Our products are books and stationery.",
            "sources": []
        }

    monkeypatch.setattr(
        conversation_routes,
        "answer_business_question",
        fake_answer
    )

    response = client.post(
        f"/businesses/{business_id}/conversations/{conversation_id}/messages",
        headers=headers,
        json={"question": "What products are available?"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["title"] == "What products are available?"
    assert len(data["messages"]) == 2

    messages = data["messages"]

    assert {message["role"] for message in messages} == {
        "user",
        "assistant"
    }

    contents = {message["content"] for message in messages}

    assert "What products are available?" in contents
    assert "Our products are books and stationery." in contents


def test_conversation_message_ai_failure(client, monkeypatch):

    headers, business_id = create_test_business(
        client,
        "conversationfailure@example.com"
    )

    create_response = create_test_conversation(
        client,
        headers,
        business_id
    )

    conversation_id = create_response.json()["id"]

    def fake_answer(business_id, question):
        raise RuntimeError("Simulated AI failure")

    monkeypatch.setattr(
        conversation_routes,
        "answer_business_question",
        fake_answer
    )

    response = client.post(
        f"/businesses/{business_id}/conversations/{conversation_id}/messages",
        headers=headers,
        json={"question": "What products are available?"}
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "Unable to process conversation message"
    )

    # Failed AI processing should not save partial messages.
    detail_response = client.get(
        f"/businesses/{business_id}/conversations/{conversation_id}",
        headers=headers
    )

    assert detail_response.status_code == 200
    assert detail_response.json()["messages"] == []


def test_conversation_without_authentication(client):

    response = client.get(
        "/businesses/00000000-0000-0000-0000-000000000001/conversations/"
    )

    assert response.status_code == 401


def test_other_user_cannot_access_conversation(client):

    owner_headers, business_id = create_test_business(
        client,
        "conversationowner@example.com"
    )

    create_response = create_test_conversation(
        client,
        owner_headers,
        business_id,
        "Private Conversation"
    )

    conversation_id = create_response.json()["id"]

    other_headers, _ = create_test_business(
        client,
        "conversationother@example.com"
    )

    response = client.get(
        f"/businesses/{business_id}/conversations/{conversation_id}",
        headers=other_headers
    )

    assert response.status_code == 404


def test_invalid_conversation_input(client):

    headers, business_id = create_test_business(
        client,
        "conversationinvalid@example.com"
    )

    response = client.post(
        f"/businesses/{business_id}/conversations/",
        headers=headers,
        json={"title": ""}
    )

    assert response.status_code == 422