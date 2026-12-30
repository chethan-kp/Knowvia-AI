from app.core.tokens import create_access_token
import pytest

def create_authenticated_user(client, email):
    """Register a test user and generate an access token."""

    response = client.post(
        "/auth/register",
        json={
            "full_name": "Business Test User",
            "email": email,
            "password": "TestPass123"
        }
    )

    assert response.status_code == 201, response.text

    user_id = response.json()["id"]

    token = create_access_token(subject=user_id)

    return {
        "Authorization": f"Bearer {token}"
    }


def test_create_business(client):

    headers = create_authenticated_user(
        client,
        "business1@example.com"
    )

    response = client.post(
        "/businesses/",
        headers=headers,
        json={
            "name": "Test Company",
            "website_url": "https://example.com"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == "Test Company"
    assert data["is_active"] is True
    assert data["website_url"].startswith("https://example.com")


def test_create_business_without_authentication(client):

    response = client.post(
        "/businesses/",
        json={
            "name": "Unauthorized Company"
        }
    )

    assert response.status_code == 401


def test_list_only_own_businesses(client):

    user1_headers = create_authenticated_user(
        client,
        "owner1@example.com"
    )

    user2_headers = create_authenticated_user(
        client,
        "owner2@example.com"
    )

    client.post(
        "/businesses/",
        headers=user1_headers,
        json={"name": "Company One"}
    )

    client.post(
        "/businesses/",
        headers=user1_headers,
        json={"name": "Company Two"}
    )

    client.post(
        "/businesses/",
        headers=user2_headers,
        json={"name": "Company Three"}
    )

    response = client.get(
        "/businesses/",
        headers=user1_headers
    )

    assert response.status_code == 200

    businesses = response.json()

    assert len(businesses) == 2

    names = [business["name"] for business in businesses]

    assert "Company One" in names
    assert "Company Two" in names
    assert "Company Three" not in names


def test_get_own_business(client):

    headers = create_authenticated_user(
        client,
        "getbusiness@example.com"
    )

    create_response = client.post(
        "/businesses/",
        headers=headers,
        json={"name": "My Company"}
    )

    business_id = create_response.json()["id"]

    response = client.get(
        f"/businesses/{business_id}",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["name"] == "My Company"


def test_update_own_business(client):

    headers = create_authenticated_user(
        client,
        "updatebusiness@example.com"
    )

    create_response = client.post(
        "/businesses/",
        headers=headers,
        json={"name": "Old Company"}
    )

    business_id = create_response.json()["id"]

    response = client.patch(
        f"/businesses/{business_id}",
        headers=headers,
        json={"name": "Updated Company"}
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Company"


def test_soft_delete_business(client):

    headers = create_authenticated_user(
        client,
        "deletebusiness@example.com"
    )

    create_response = client.post(
        "/businesses/",
        headers=headers,
        json={"name": "Company To Delete"}
    )

    business_id = create_response.json()["id"]

    delete_response = client.delete(
        f"/businesses/{business_id}",
        headers=headers
    )

    assert delete_response.status_code == 200
    assert delete_response.json()["message"] == (
        "Business deactivated successfully"
    )

    # A deactivated business should not be available by ID.
    get_response = client.get(
        f"/businesses/{business_id}",
        headers=headers
    )

    assert get_response.status_code == 404


def test_other_user_cannot_access_business(client):

    owner_headers = create_authenticated_user(
        client,
        "realowner@example.com"
    )

    other_headers = create_authenticated_user(
        client,
        "otheruser@example.com"
    )

    create_response = client.post(
        "/businesses/",
        headers=owner_headers,
        json={"name": "Private Company"}
    )

    business_id = create_response.json()["id"]

    # Another user cannot view it.
    get_response = client.get(
        f"/businesses/{business_id}",
        headers=other_headers
    )

    assert get_response.status_code == 404

    # Another user cannot update it.
    update_response = client.patch(
        f"/businesses/{business_id}",
        headers=other_headers,
        json={"name": "Hacked Company"}
    )

    assert update_response.status_code == 404

    # Another user cannot delete it.
    delete_response = client.delete(
        f"/businesses/{business_id}",
        headers=other_headers
    )

    assert delete_response.status_code == 404

    # The actual owner should still have access.
    owner_response = client.get(
        f"/businesses/{business_id}",
        headers=owner_headers
    )

    assert owner_response.status_code == 200
    assert owner_response.json()["name"] == "Private Company"
    # ==========================================
# Business ownership transfer utility tests
# ==========================================

import sqlite3

import app.db.transfer_business_ownership as ownership_transfer


def create_transfer_test_database(
    database_path,
    old_email="old@example.test",
    new_email="new@example.test",
    destination_active=1,
    add_business=True
):

    with sqlite3.connect(database_path) as connection:

        connection.execute("PRAGMA foreign_keys=ON")

        connection.execute("""
            CREATE TABLE users (
                id TEXT PRIMARY KEY,
                email TEXT UNIQUE NOT NULL,
                is_active INTEGER NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE businesses (
                id TEXT PRIMARY KEY,
                owner_user_id TEXT NOT NULL,
                FOREIGN KEY (owner_user_id) REFERENCES users(id)
            )
        """)

        connection.execute("""
            CREATE TABLE conversations (
                id TEXT PRIMARY KEY,
                business_id TEXT NOT NULL,
                user_id TEXT,
                FOREIGN KEY (business_id) REFERENCES businesses(id),
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        connection.execute(
            "INSERT INTO users VALUES (?, ?, ?)",
            ("old-user", old_email, 1)
        )

        connection.execute(
            "INSERT INTO users VALUES (?, ?, ?)",
            ("new-user", new_email, destination_active)
        )

        if add_business:

            connection.execute(
                "INSERT INTO businesses VALUES (?, ?)",
                ("business-1", "old-user")
            )

            connection.execute(
                "INSERT INTO conversations VALUES (?, ?, ?)",
                ("conversation-1", "business-1", "old-user")
            )


def configure_transfer_test(
    monkeypatch,
    database_path,
    old_email="old@example.test",
    new_email="new@example.test"
):

    monkeypatch.setattr(
        ownership_transfer,
        "DATABASE_PATH",
        database_path
    )

    monkeypatch.setattr(
        ownership_transfer,
        "OLD_EMAIL",
        old_email
    )

    monkeypatch.setattr(
        ownership_transfer,
        "NEW_EMAIL",
        new_email
    )


def test_transfer_business_ownership_success(
    tmp_path,
    monkeypatch
):

    database_path = tmp_path / "transfer_test.db"

    create_transfer_test_database(database_path)

    configure_transfer_test(
        monkeypatch,
        database_path
    )

    ownership_transfer.transfer_ownership()

    with sqlite3.connect(database_path) as connection:

        business_owner = connection.execute(
            "SELECT owner_user_id FROM businesses WHERE id = ?",
            ("business-1",)
        ).fetchone()[0]

        conversation_owner = connection.execute(
            "SELECT user_id FROM conversations WHERE id = ?",
            ("conversation-1",)
        ).fetchone()[0]

        assert business_owner == "new-user"
        assert conversation_owner == "new-user"


def test_transfer_fails_when_account_is_missing(
    tmp_path,
    monkeypatch
):

    database_path = tmp_path / "missing_account.db"

    create_transfer_test_database(database_path)

    configure_transfer_test(
        monkeypatch,
        database_path,
        old_email="missing@example.test"
    )

    with pytest.raises(ValueError, match="accounts were not found"):
        ownership_transfer.transfer_ownership()

    with sqlite3.connect(database_path) as connection:

        owner = connection.execute(
            "SELECT owner_user_id FROM businesses"
        ).fetchone()[0]

        assert owner == "old-user"


def test_transfer_fails_when_destination_is_inactive(
    tmp_path,
    monkeypatch
):

    database_path = tmp_path / "inactive_account.db"

    create_transfer_test_database(
        database_path,
        destination_active=0
    )

    configure_transfer_test(
        monkeypatch,
        database_path
    )

    with pytest.raises(ValueError, match="inactive"):
        ownership_transfer.transfer_ownership()


def test_transfer_fails_when_no_businesses_exist(
    tmp_path,
    monkeypatch
):

    database_path = tmp_path / "no_business.db"

    create_transfer_test_database(
        database_path,
        add_business=False
    )

    configure_transfer_test(
        monkeypatch,
        database_path
    )

    with pytest.raises(ValueError, match="No businesses"):
        ownership_transfer.transfer_ownership()


def test_transfer_rolls_back_on_database_error(
    tmp_path,
    monkeypatch
):

    database_path = tmp_path / "rollback_test.db"

    create_transfer_test_database(database_path)

    # Simulate a database failure during ownership update.
    with sqlite3.connect(database_path) as connection:

        connection.execute("""
            CREATE TRIGGER prevent_business_transfer
            BEFORE UPDATE ON businesses
            BEGIN
                SELECT RAISE(ABORT, 'Simulated transfer failure');
            END;
        """)

    configure_transfer_test(
        monkeypatch,
        database_path
    )

    with pytest.raises(sqlite3.IntegrityError):
        ownership_transfer.transfer_ownership()

    with sqlite3.connect(database_path) as connection:

        owner = connection.execute(
            "SELECT owner_user_id FROM businesses"
        ).fetchone()[0]

        assert owner == "old-user"