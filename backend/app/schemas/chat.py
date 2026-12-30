from uuid import UUID

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(
        min_length=2,
        max_length=2000
    )


class ChatSourceResponse(BaseModel):
    chunk_id: str
    document_id: UUID
    source_id: UUID
    similarity: float


class ChatResponse(BaseModel):
    business_id: UUID
    question: str
    answer: str
    sources: list[ChatSourceResponse]