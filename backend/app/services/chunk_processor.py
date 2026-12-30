from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models import (
    KnowledgeChunk,
    KnowledgeDocument,
    KnowledgeSource
)

from app.services.text_chunker import split_text_into_chunks
from app.services.embedding_service import generate_embeddings
from app.services.vector_store import (
    get_business_collection,
    store_business_chunks
)


def process_document_chunks(
    db: Session,
    document: KnowledgeDocument
) -> int:
    """Create text chunks, generate embeddings and store them."""

    chunks = split_text_into_chunks(document.content)

    if not chunks:
        raise ValueError("Document contains no text to process")

    source = db.get(KnowledgeSource, document.source_id)

    if source is None:
        raise ValueError("Knowledge source not found")

    if source.business_id is None:
        raise ValueError("Business ownership is required")

    try:
        # Remove previously generated database chunks.
        db.execute(
            delete(KnowledgeChunk).where(
                KnowledgeChunk.document_id == document.id
            )
        )

        # Create new database chunks.
        records = [
            KnowledgeChunk(
                document_id=document.id,
                chunk_index=index,
                content=content
            )
            for index, content in enumerate(chunks)
        ]

        db.add_all(records)
        db.flush()

        # Generate numerical embeddings.
        embeddings = generate_embeddings(chunks)

        # Get the business-specific vector collection.
        collection = get_business_collection(source.business_id)

        # Remove old vectors belonging to this document.
        collection.delete(
            where={"document_id": str(document.id)}
        )

        # Prepare vector metadata.
        metadatas = [
            {
                "business_id": str(source.business_id),
                "document_id": str(document.id),
                "source_id": str(source.id),
                "chunk_index": index
            }
            for index in range(len(records))
        ]

        # Store the text chunks and embeddings.
        store_business_chunks(
            business_id=source.business_id,
            chunk_ids=[str(record.id) for record in records],
            texts=chunks,
            embeddings=embeddings,
            metadatas=metadatas
        )

        db.commit()

        print(f"Created {len(chunks)} chunks")
        print(f"Generated {len(embeddings)} embeddings")
        print("Stored vectors in ChromaDB successfully")

        return len(chunks)

    except Exception:
        db.rollback()
        raise