
from sqlalchemy.orm import Session

from app.models import KnowledgeSource, KnowledgeDocument
from app.services.document_extractor import extract_document_content
from app.services.chunk_processor import process_document_chunks


def process_uploaded_document(
    db: Session,
    source: KnowledgeSource,
    file_bytes: bytes
) -> KnowledgeDocument:
    """Extract, chunk, embed and store an uploaded document."""

    try:
        extracted = extract_document_content(
            file_bytes=file_bytes,
            filename=source.original_filename
        )

        document = KnowledgeDocument(
            source_id=source.id,
            page_title=extracted["title"],
            content=extracted["content"]
        )

        db.add(document)
        db.flush()

        chunk_count = process_document_chunks(
            db=db,
            document=document
        )

        source.status = "completed"
        source.error_message = None

        db.commit()
        db.refresh(document)

        print(
            f"Document processed successfully: {chunk_count} chunks"
        )

        return document

    except Exception as exc:
        db.rollback()

        failed_source = db.get(
            KnowledgeSource,
            source.id
        )

        if failed_source:
            failed_source.status = "failed"
            failed_source.error_message = str(exc)[:500]
            db.commit()

        raise
