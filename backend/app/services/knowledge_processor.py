from sqlalchemy.orm import Session

from app.models import KnowledgeSource, KnowledgeDocument
from app.services.website_fetcher import fetch_website_html
from app.services.website_parser import extract_website_content
from app.services.chunk_processor import process_document_chunks


def process_website_source(
    db: Session,
    source: KnowledgeSource
) -> KnowledgeDocument:

    source.status = "processing"
    source.error_message = None
    db.commit()

    try:
        # Download website HTML.
        html = fetch_website_html(source.source_url)

        # Extract readable website content.
        extracted = extract_website_content(html)

        # Create the knowledge document.
        document = KnowledgeDocument(
            source_id=source.id,
            page_title=extracted["title"],
            content=extracted["content"]
        )

        db.add(document)
        db.flush()

        # Split and save the document into chunks.
        chunk_count = process_document_chunks(db, document)

        # Mark processing as completed.
        source.status = "completed"
        source.error_message = None

        db.commit()
        db.refresh(document)

        print(f"Website processed successfully: {chunk_count} chunks")

        return document

    except Exception:
        db.rollback()

        failed_source = db.get(KnowledgeSource, source.id)

        if failed_source:
            failed_source.status = "failed"
            failed_source.error_message = (
                "Website processing failed. Check application logs."
            )
            db.commit()

        raise