from app.core.tokens import create_access_token


def create_test_business(client, email):

    register_response = client.post(
        "/auth/register",
        json={
            "full_name": "Widget Test User",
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

    business_response = client.post(
        "/businesses/",
        headers=headers,
        json={"name": "Widget Test Business"}
    )

    assert business_response.status_code == 201

    return headers, business_response.json()["id"]


def create_widget(client, headers, business_id, domains):

    return client.post(
        f"/businesses/{business_id}/widget/",
        headers=headers,
        json={"allowed_domains": domains}
    )


def test_create_widget_and_normalize_domains(client):

    headers, business_id = create_test_business(
        client,
        "widgetcreate@example.com"
    )

    response = create_widget(
        client,
        headers,
        business_id,
        [" Example.COM ", "localhost"]
    )

    assert response.status_code == 201

    data = response.json()

    assert data["business_id"] == business_id
    assert data["allowed_domains"] == [
        "example.com",
        "localhost"
    ]
    assert data["is_active"] is True


def test_prevent_duplicate_widget(client):

    headers, business_id = create_test_business(
        client,
        "widgetduplicate@example.com"
    )

    first_response = create_widget(
        client,
        headers,
        business_id,
        ["example.com"]
    )

    second_response = create_widget(
        client,
        headers,
        business_id,
        ["another.com"]
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_get_widget(client):

    headers, business_id = create_test_business(
        client,
        "widgetget@example.com"
    )

    create_widget(
        client,
        headers,
        business_id,
        ["example.com"]
    )

    response = client.get(
        f"/businesses/{business_id}/widget/",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["allowed_domains"] == ["example.com"]


def test_update_widget(client):

    headers, business_id = create_test_business(
        client,
        "widgetupdate@example.com"
    )

    create_widget(
        client,
        headers,
        business_id,
        ["example.com"]
    )

    response = client.patch(
        f"/businesses/{business_id}/widget/",
        headers=headers,
        json={
            "allowed_domains": ["newdomain.com"],
            "is_active": False
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["allowed_domains"] == ["newdomain.com"]
    assert data["is_active"] is False


def test_reject_invalid_widget_domain(client):

    headers, business_id = create_test_business(
        client,
        "widgetinvalid@example.com"
    )

    response = create_widget(
        client,
        headers,
        business_id,
        ["https://example.com/path"]
    )

    assert response.status_code == 422


def test_widget_requires_authentication(client):

    response = client.post(
        "/businesses/00000000-0000-0000-0000-000000000001/widget/",
        json={"allowed_domains": ["example.com"]}
    )

    assert response.status_code == 401


def test_other_user_cannot_manage_widget(client):

    owner_headers, business_id = create_test_business(
        client,
        "widgetowner@example.com"
    )

    create_widget(
        client,
        owner_headers,
        business_id,
        ["example.com"]
    )

    other_headers, _ = create_test_business(
        client,
        "widgetother@example.com"
    )

    get_response = client.get(
        f"/businesses/{business_id}/widget/",
        headers=other_headers
    )

    update_response = client.patch(
        f"/businesses/{business_id}/widget/",
        headers=other_headers,
        json={"is_active": False}
    )

    assert get_response.status_code == 404
    assert update_response.status_code == 404