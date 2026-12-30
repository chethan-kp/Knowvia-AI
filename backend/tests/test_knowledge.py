from app.core.tokens import create_access_token
from app.api.routes import knowledge as knowledge_routes
import pytest

def create_test_business(client, email):
    """Register a user, authenticate, and create a business."""

    register_response = client.post(
        "/auth/register",
        json={
            "full_name": "Knowledge Test User",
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
        json={
            "name": "Knowledge Test Business"
        }
    )

    assert business_response.status_code == 201

    business_id = business_response.json()["id"]

    return headers, business_id


def add_test_source(client, headers, business_id):
    """Create a website knowledge source."""

    return client.post(
        f"/businesses/{business_id}/knowledge-sources/",
        headers=headers,
        json={
            "source_url": "https://example.com"
        }
    )


def test_add_knowledge_source(client):

    headers, business_id = create_test_business(
        client,
        "knowledge1@example.com"
    )

    response = add_test_source(
        client,
        headers,
        business_id
    )

    assert response.status_code == 201

    data = response.json()

    assert data["business_id"] == business_id
    assert data["source_type"] == "website"
    assert data["status"] == "pending"
    assert data["source_url"].startswith("https://example.com")


def test_add_knowledge_source_without_authentication(client):

    response = client.post(
        "/businesses/00000000-0000-0000-0000-000000000001/knowledge-sources/",
        json={
            "source_url": "https://example.com"
        }
    )

    assert response.status_code == 401


def test_invalid_knowledge_source_url(client):

    headers, business_id = create_test_business(
        client,
        "invalidurl@example.com"
    )

    response = client.post(
        f"/businesses/{business_id}/knowledge-sources/",
        headers=headers,
        json={
            "source_url": "not-a-valid-url"
        }
    )

    assert response.status_code == 422


def test_list_knowledge_sources(client):

    headers, business_id = create_test_business(
        client,
        "listknowledge@example.com"
    )

    add_test_source(client, headers, business_id)
    add_test_source(client, headers, business_id)

    response = client.get(
        f"/businesses/{business_id}/knowledge-sources/",
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 2

    assert all(
        source["status"] == "pending"
        for source in response.json()
    )


def test_process_knowledge_source_success(client, monkeypatch):

    headers, business_id = create_test_business(
        client,
        "processknowledge@example.com"
    )

    source_response = add_test_source(
        client,
        headers,
        business_id
    )

    source_id = source_response.json()["id"]

    # Mock website processing to avoid real network and AI calls.
    def fake_process_website_source(db, source):
        source.status = "completed"
        db.commit()

    monkeypatch.setattr(
        knowledge_routes,
        "process_website_source",
        fake_process_website_source
    )

    response = client.post(
        f"/businesses/{business_id}/knowledge-sources/{source_id}/process",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["status"] == "completed"

    # A completed source should not be processed again.
    second_response = client.post(
        f"/businesses/{business_id}/knowledge-sources/{source_id}/process",
        headers=headers
    )

    assert second_response.status_code == 409


def test_process_knowledge_source_failure(client, monkeypatch):

    headers, business_id = create_test_business(
        client,
        "failedprocess@example.com"
    )

    source_response = add_test_source(
        client,
        headers,
        business_id
    )

    source_id = source_response.json()["id"]

    # Simulate an internal processing failure.
    def fake_failed_processing(db, source):
        raise RuntimeError("Simulated processing failure")

    monkeypatch.setattr(
        knowledge_routes,
        "process_website_source",
        fake_failed_processing
    )

    response = client.post(
        f"/businesses/{business_id}/knowledge-sources/{source_id}/process",
        headers=headers
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "Website processing failed. Check application logs."
    )


def test_get_documents_and_chunks(client):

    headers, business_id = create_test_business(
        client,
        "getdocuments@example.com"
    )

    source_response = add_test_source(
        client,
        headers,
        business_id
    )

    source_id = source_response.json()["id"]

    documents_response = client.get(
        f"/businesses/{business_id}/knowledge-sources/{source_id}/documents",
        headers=headers
    )

    chunks_response = client.get(
        f"/businesses/{business_id}/knowledge-sources/{source_id}/chunks",
        headers=headers
    )

    assert documents_response.status_code == 200
    assert documents_response.json() == []

    assert chunks_response.status_code == 200
    assert chunks_response.json() == []


def test_other_user_cannot_access_knowledge_source(client):

    owner_headers, business_id = create_test_business(
        client,
        "knowledgeowner@example.com"
    )

    source_response = add_test_source(
        client,
        owner_headers,
        business_id
    )

    source_id = source_response.json()["id"]

    other_headers, _ = create_test_business(
        client,
        "knowledgeother@example.com"
    )

    # Another user cannot list this business's sources.
    list_response = client.get(
        f"/businesses/{business_id}/knowledge-sources/",
        headers=other_headers
    )

    assert list_response.status_code == 404

    # Another user cannot process this source.
    process_response = client.post(
        f"/businesses/{business_id}/knowledge-sources/{source_id}/process",
        headers=other_headers
    )

    assert process_response.status_code == 404

    # Another user cannot retrieve its documents.
    documents_response = client.get(
        f"/businesses/{business_id}/knowledge-sources/{source_id}/documents",
        headers=other_headers
    )

    assert documents_response.status_code == 404

    # Another user cannot retrieve its chunks.
    chunks_response = client.get(
        f"/businesses/{business_id}/knowledge-sources/{source_id}/chunks",
        headers=other_headers
    )

    assert chunks_response.status_code == 404
    # ==========================================
# Website knowledge processor unit tests
# ==========================================

from sqlalchemy.orm import sessionmaker

from app.models import User, Business, KnowledgeSource, KnowledgeDocument

from app.services import (
    knowledge_processor as knowledge_processor_service
)


def _create_website_processor_source(test_engine, email):

    TestingSessionLocal = sessionmaker(bind=test_engine)
    db = TestingSessionLocal()

    user = User(
        full_name="Website Processor User",
        email=email,
        password_hash="test-password-hash"
    )

    db.add(user)
    db.flush()

    business = Business(
        name="Website Processor Business",
        owner_user_id=user.id
    )

    db.add(business)
    db.flush()

    source = KnowledgeSource(
        business_id=business.id,
        source_type="website",
        source_url="https://example.com",
        status="pending"
    )

    db.add(source)
    db.commit()
    db.refresh(source)

    return db, source


def test_website_processor_success(test_engine, monkeypatch):

    db, source = _create_website_processor_source(
        test_engine,
        "websiteprocesssuccess@example.com"
    )

    monkeypatch.setattr(
        knowledge_processor_service,
        "fetch_website_html",
        lambda url: "<html>Example website</html>"
    )

    monkeypatch.setattr(
        knowledge_processor_service,
        "extract_website_content",
        lambda html: {
            "title": "Example Website",
            "content": "Knowvia AI website knowledge content."
        }
    )

    monkeypatch.setattr(
        knowledge_processor_service,
        "process_document_chunks",
        lambda db, document: 2
    )

    try:
        document = knowledge_processor_service.process_website_source(
            db,
            source
        )

        db.refresh(source)

        assert document.page_title == "Example Website"
        assert "Knowvia AI" in document.content
        assert source.status == "completed"
        assert source.error_message is None

        saved_document = db.query(KnowledgeDocument).filter_by(
            source_id=source.id
        ).first()

        assert saved_document is not None

    finally:
        db.close()


def test_website_processor_marks_source_failed(
    test_engine,
    monkeypatch
):

    db, source = _create_website_processor_source(
        test_engine,
        "websiteprocessfail@example.com"
    )

    def failed_fetch(url):
        raise RuntimeError("Simulated website fetch failure")

    monkeypatch.setattr(
        knowledge_processor_service,
        "fetch_website_html",
        failed_fetch
    )

    try:
        with pytest.raises(RuntimeError, match="website fetch failure"):
            knowledge_processor_service.process_website_source(
                db,
                source
            )

        db.refresh(source)

        assert source.status == "failed"

        assert source.error_message == (
            "Website processing failed. Check application logs."
        )

    finally:
        db.close()