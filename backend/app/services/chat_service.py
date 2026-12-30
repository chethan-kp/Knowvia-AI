from uuid import UUID

from app.services.retrieval_service import search_business_knowledge
from app.services.llm_service import generate_answer


def answer_business_question(
    business_id: UUID,
    question: str,
    top_k: int = 5
) -> dict:
    """Answer a business question using RAG."""

    if not question or not question.strip():
        raise ValueError("Question cannot be empty")

    # Step 1: Retrieve relevant website information.
    results = search_business_knowledge(
        business_id=business_id,
        query_text=question,
        top_k=top_k
    )

    # Step 2: Handle cases where no knowledge is available.
    if not results:
        return {
            "answer": (
                "I couldn't find relevant information in "
                "this business's knowledge base."
            ),
            "sources": []
        }

    # Step 3: Build context from retrieved text chunks.
    context_parts = []

    for index, result in enumerate(results, start=1):
        context_parts.append(
            f"Reference {index}:\n{result['content']}"
        )

    context = "\n\n".join(context_parts)

    # Step 4: Generate an answer using Groq.
    answer = generate_answer(
        question=question,
        context=context
    )

    # Step 5: Prepare source references.
    sources = [
        {
            "chunk_id": result["chunk_id"],
            "document_id": result["metadata"].get("document_id"),
            "source_id": result["metadata"].get("source_id"),
            "similarity": result["similarity"]
        }
        for result in results
    ]

    return {
        "answer": answer,
        "sources": sources
    }