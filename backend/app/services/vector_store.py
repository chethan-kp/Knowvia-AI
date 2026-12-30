from pathlib import Path
from uuid import UUID

import chromadb


# Store ChromaDB data inside the backend folder.
CHROMA_DIR = Path(__file__).resolve().parents[2] / "chroma_data"

_client = None


def get_chroma_client():
    """Create and reuse a persistent ChromaDB client."""

    global _client

    if _client is None:
        CHROMA_DIR.mkdir(parents=True, exist_ok=True)

        _client = chromadb.PersistentClient(
            path=str(CHROMA_DIR)
        )

    return _client


def get_business_collection(business_id: UUID):
    """Get a separate vector collection for each business."""

    business_key = UUID(str(business_id)).hex

    return get_chroma_client().get_or_create_collection(
        name=f"business_{business_key}",
        metadata={"hnsw:space": "cosine"}
    )


def store_business_chunks(
    business_id: UUID,
    chunk_ids: list[str],
    texts: list[str],
    embeddings: list[list[float]],
    metadatas: list[dict[str, str | int]]
) -> int:
    """Store text chunks and their embeddings in ChromaDB."""

    if not (
        len(chunk_ids)
        == len(texts)
        == len(embeddings)
        == len(metadatas)
    ):
        raise ValueError("All input lists must have equal lengths")

    if not chunk_ids:
        return 0

    if any(len(vector) != 384 for vector in embeddings):
        raise ValueError("Expected 384-dimensional embeddings")

    if any(not text.strip() for text in texts):
        raise ValueError("Text chunks cannot be empty")

    collection = get_business_collection(business_id)

    collection.upsert(
        ids=chunk_ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return collection.count()