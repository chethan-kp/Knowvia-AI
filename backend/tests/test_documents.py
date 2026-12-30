from io import BytesIO
from uuid import uuid4
from docx import Document
from pypdf import PdfWriter

from app.core.tokens import create_access_token
from app.api.routes import documents as document_routes


def create_test_business(client, email):

    register_response = client.post(
        "/auth/register",
        json={
            "full_name": "Document Test User",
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
            "name": "Document Test Business"
        }
    )

    assert business_response.status_code == 201

    business_id = business_response.json()["id"]

    return headers, business_id


def upload_file(
    client,
    headers,
    business_id,
    filename,
    file_bytes,
    content_type="application/octet-stream"
):

    return client.post(
        f"/businesses/{business_id}/documents/upload",
        headers=headers,
        files={
            "file": (
                filename,
                file_bytes,
                content_type
            )
        }
    )


def create_valid_docx():

    document = Document()

    document.add_paragraph(
        "Knowvia AI document testing content."
    )

    buffer = BytesIO()
    document.save(buffer)

    return buffer.getvalue()


def create_valid_pdf():

    writer = PdfWriter()

    writer.add_blank_page(
        width=72,
        height=72
    )

    buffer = BytesIO()
    writer.write(buffer)

    return buffer.getvalue()


def mock_successful_processing(monkeypatch):

    def fake_process(db, source, file_bytes):
        source.status = "completed"
        db.commit()

    monkeypatch.setattr(
        document_routes,
        "process_uploaded_document",
        fake_process
    )


def test_upload_valid_txt(client, monkeypatch):

    mock_successful_processing(monkeypatch)

    headers, business_id = create_test_business(
        client,
        "documenttxt@example.com"
    )

    response = upload_file(
        client,
        headers,
        business_id,
        "knowledge.txt",
        b"Knowvia AI document testing content.",
        "text/plain"
    )

    assert response.status_code == 201

    data = response.json()

    assert data["source_type"] == "document"
    assert data["original_filename"] == "knowledge.txt"
    assert data["status"] == "completed"
    assert data["source_url"] is None


def test_upload_valid_docx(client, monkeypatch):

    mock_successful_processing(monkeypatch)

    headers, business_id = create_test_business(
        client,
        "documentdocx@example.com"
    )

    response = upload_file(
        client,
        headers,
        business_id,
        "knowledge.docx",
        create_valid_docx(),
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )

    assert response.status_code == 201
    assert response.json()["status"] == "completed"
    assert response.json()["original_filename"] == "knowledge.docx"


def test_upload_valid_pdf(client, monkeypatch):

    mock_successful_processing(monkeypatch)

    headers, business_id = create_test_business(
        client,
        "documentpdf@example.com"
    )

    response = upload_file(
        client,
        headers,
        business_id,
        "knowledge.pdf",
        create_valid_pdf(),
        "application/pdf"
    )

    assert response.status_code == 201
    assert response.json()["status"] == "completed"
    assert response.json()["original_filename"] == "knowledge.pdf"


def test_reject_unsupported_file_type(client):

    headers, business_id = create_test_business(
        client,
        "unsupported@example.com"
    )

    response = upload_file(
        client,
        headers,
        business_id,
        "malware.exe",
        b"Sample content"
    )

    assert response.status_code == 415


def test_reject_invalid_pdf(client):

    headers, business_id = create_test_business(
        client,
        "invalidpdf@example.com"
    )

    response = upload_file(
        client,
        headers,
        business_id,
        "invalid.pdf",
        b"This is not a PDF file",
        "application/pdf"
    )

    assert response.status_code == 422
    assert "PDF" in response.json()["detail"]


def test_reject_invalid_docx(client):

    headers, business_id = create_test_business(
        client,
        "invaliddocx@example.com"
    )

    response = upload_file(
        client,
        headers,
        business_id,
        "invalid.docx",
        b"This is not a DOCX file"
    )

    assert response.status_code == 422


def test_reject_binary_txt(client):

    headers, business_id = create_test_business(
        client,
        "binarytxt@example.com"
    )

    response = upload_file(
        client,
        headers,
        business_id,
        "binary.txt",
        b"Invalid\x00binary content",
        "text/plain"
    )

    assert response.status_code == 422


def test_reject_empty_file(client):

    headers, business_id = create_test_business(
        client,
        "emptyfile@example.com"
    )

    response = upload_file(
        client,
        headers,
        business_id,
        "empty.txt",
        b"",
        "text/plain"
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Uploaded file is empty"


def test_reject_file_over_10mb(client):

    headers, business_id = create_test_business(
        client,
        "largefile@example.com"
    )

    large_file = b"A" * (
        document_routes.MAX_FILE_SIZE + 1
    )

    response = upload_file(
        client,
        headers,
        business_id,
        "large.txt",
        large_file,
        "text/plain"
    )

    assert response.status_code == 413


def test_upload_without_authentication(client):

    business_headers, business_id = create_test_business(
        client,
        "noauthdocument@example.com"
    )

    response = upload_file(
        client,
        {},
        business_id,
        "knowledge.txt",
        b"Sample content",
        "text/plain"
    )

    assert response.status_code == 401


def test_other_user_cannot_upload_document(client):

    owner_headers, business_id = create_test_business(
        client,
        "documentowner@example.com"
    )

    other_headers, _ = create_test_business(
        client,
        "documentother@example.com"
    )

    response = upload_file(
        client,
        other_headers,
        business_id,
        "private.txt",
        b"Private content",
        "text/plain"
    )

    assert response.status_code == 404


def test_document_processing_value_error(client, monkeypatch):

    headers, business_id = create_test_business(
        client,
        "documentvalueerror@example.com"
    )

    def fake_processing(db, source, file_bytes):
        raise ValueError("No readable text found")

    monkeypatch.setattr(
        document_routes,
        "process_uploaded_document",
        fake_processing
    )

    response = upload_file(
        client,
        headers,
        business_id,
        "emptycontent.txt",
        b"Some content",
        "text/plain"
    )

    assert response.status_code == 422
    assert "No readable text found" in response.json()["detail"]


def test_document_processing_server_error(client, monkeypatch):

    headers, business_id = create_test_business(
        client,
        "documentservererror@example.com"
    )

    def fake_processing(db, source, file_bytes):
        raise RuntimeError("Simulated processing error")

    monkeypatch.setattr(
        document_routes,
        "process_uploaded_document",
        fake_processing
    )

    response = upload_file(
        client,
        headers,
        business_id,
        "servererror.txt",
        b"Some content",
        "text/plain"
    )

    assert response.status_code == 502

    assert response.json()["detail"] == (
        "Document processing failed. Check application logs."
    )
    # ==========================================
# Document and chunk processor unit tests
# ==========================================

import pytest

from sqlalchemy import select, func
from sqlalchemy.orm import sessionmaker

from app.models import (
    User,
    Business,
    KnowledgeSource,
    KnowledgeDocument,
    KnowledgeChunk
)

from app.services import (
    chunk_processor as chunk_processor_service,
    document_processor as document_processor_service
)


def _create_processor_test_source(test_engine, email):

    TestingSessionLocal = sessionmaker(bind=test_engine)
    db = TestingSessionLocal()

    user = User(
        full_name="Processor Test User",
        email=email,
        password_hash="test-password-hash"
    )

    db.add(user)
    db.flush()

    business = Business(
        name="Processor Test Business",
        owner_user_id=user.id
    )

    db.add(business)
    db.flush()

    source = KnowledgeSource(
        business_id=business.id,
        source_type="document",
        original_filename="sample.txt",
        status="processing"
    )

    db.add(source)
    db.commit()
    db.refresh(source)

    return db, source


def test_chunk_processor_success(test_engine, monkeypatch):

    db, source = _create_processor_test_source(
        test_engine,
        "chunksuccess@example.com"
    )

    document = KnowledgeDocument(
        source_id=source.id,
        page_title="Sample Document",
        content="Knowvia AI processes knowledge into searchable chunks."
    )

    db.add(document)
    db.commit()
    db.refresh(document)

    captured = {}

    class FakeCollection:

        def delete(self, where):
            captured["delete_where"] = where

    monkeypatch.setattr(
        chunk_processor_service,
        "generate_embeddings",
        lambda chunks: [[0.1] * 384 for _ in chunks]
    )

    monkeypatch.setattr(
        chunk_processor_service,
        "get_business_collection",
        lambda business_id: FakeCollection()
    )

    def fake_store(**kwargs):
        captured.update(kwargs)
        return len(kwargs["texts"])

    monkeypatch.setattr(
        chunk_processor_service,
        "store_business_chunks",
        fake_store
    )

    try:
        count = chunk_processor_service.process_document_chunks(
            db,
            document
        )

        saved_chunks = db.scalars(
            select(KnowledgeChunk).where(
                KnowledgeChunk.document_id == document.id
            )
        ).all()

        assert count >= 1
        assert len(saved_chunks) == count
        assert len(captured["embeddings"]) == count
        assert captured["business_id"] == source.business_id
        assert captured["delete_where"] == {
            "document_id": str(document.id)
        }

    finally:
        db.close()


def test_chunk_processor_rejects_empty_document(test_engine):

    db, source = _create_processor_test_source(
        test_engine,
        "chunkempty@example.com"
    )

    document = KnowledgeDocument(
        source_id=source.id,
        page_title="Empty Document",
        content="   "
    )

    try:
        with pytest.raises(ValueError, match="no text"):
            chunk_processor_service.process_document_chunks(
                db,
                document
            )
    finally:
        db.close()


def test_chunk_processor_rejects_missing_source(test_engine):

    db, source = _create_processor_test_source(
        test_engine,
        "chunkmissing@example.com"
    )

    document = KnowledgeDocument(
        source_id=uuid4(),
        page_title="Missing Source",
        content="Some document content."
    )

    try:
        with pytest.raises(ValueError, match="source not found"):
            chunk_processor_service.process_document_chunks(
                db,
                document
            )
    finally:
        db.close()


def test_chunk_processor_rolls_back_on_embedding_failure(
    test_engine,
    monkeypatch
):

    db, source = _create_processor_test_source(
        test_engine,
        "chunkrollback@example.com"
    )

    document = KnowledgeDocument(
        source_id=source.id,
        page_title="Rollback Document",
        content="Some content that needs chunking."
    )

    db.add(document)
    db.commit()
    db.refresh(document)

    def failed_embeddings(chunks):
        raise RuntimeError("Embedding service failed")

    monkeypatch.setattr(
        chunk_processor_service,
        "generate_embeddings",
        failed_embeddings
    )

    try:
        with pytest.raises(RuntimeError, match="Embedding service failed"):
            chunk_processor_service.process_document_chunks(
                db,
                document
            )

        chunk_count = db.scalar(
            select(func.count(KnowledgeChunk.id)).where(
                KnowledgeChunk.document_id == document.id
            )
        )

        assert chunk_count == 0

    finally:
        db.close()


def test_document_processor_success(test_engine, monkeypatch):

    db, source = _create_processor_test_source(
        test_engine,
        "docprocessor@example.com"
    )

    monkeypatch.setattr(
        document_processor_service,
        "extract_document_content",
        lambda file_bytes, filename: {
            "title": filename,
            "content": "Extracted Knowvia AI document content."
        }
    )

    monkeypatch.setattr(
        document_processor_service,
        "process_document_chunks",
        lambda db, document: 2
    )

    try:
        document = document_processor_service.process_uploaded_document(
            db=db,
            source=source,
            file_bytes=b"sample file"
        )

        db.refresh(source)

        assert document.page_title == "sample.txt"
        assert "Extracted Knowvia AI" in document.content
        assert source.status == "completed"
        assert source.error_message is None

    finally:
        db.close()


def test_document_processor_marks_source_failed(
    test_engine,
    monkeypatch
):

    db, source = _create_processor_test_source(
        test_engine,
        "docprocessfail@example.com"
    )

    def failed_extraction(file_bytes, filename):
        raise ValueError("Invalid document content")

    monkeypatch.setattr(
        document_processor_service,
        "extract_document_content",
        failed_extraction
    )

    try:
        with pytest.raises(ValueError, match="Invalid document"):
            document_processor_service.process_uploaded_document(
                db=db,
                source=source,
                file_bytes=b"invalid file"
            )

        db.refresh(source)

        assert source.status == "failed"
        assert "Invalid document content" in source.error_message

    finally:
        db.close()
