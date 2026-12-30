from uuid import UUID

from app.services.embedding_service import generate_embedding
from app.services.vector_store import get_business_collection


def search_business_knowledge(
    business_id: UUID,
    query_text: str,
    top_k: int = 5
) -> list[dict]:
    """Find relevant website knowledge using semantic search."""

    if not query_text or not query_text.strip():
        raise ValueError("Search query cannot be empty")

    if not 1 <= top_k <= 20:
        raise ValueError("top_k must be between 1 and 20")

    # Get the business-specific vector collection.
    collection = get_business_collection(business_id)

    total_chunks = collection.count()

    if total_chunks == 0:
        return []

    # Convert the user's question into an embedding.
    query_embedding = generate_embedding(query_text)

    # Search for the most relevant stored vectors.
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, total_chunks),
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    matches = []

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results["distances"][0]
    ids = results["ids"][0]

    for chunk_id, document, metadata, distance in zip(
        ids,
        documents,
        metadatas,
        distances
    ):
        matches.append({
            "chunk_id": chunk_id,
            "content": document,
            "metadata": metadata or {},
            "similarity": round(1 - distance, 4)
        })

    return matches