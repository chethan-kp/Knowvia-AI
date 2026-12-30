
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class PublicWidgetChatRequest(BaseModel):

    visitor_id: str = Field(
        min_length=8,
        max_length=100,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{7,99}$"
    )

    conversation_id: UUID | None = None

    question: str = Field(
        min_length=1,
        max_length=4000
    )

    @field_validator("visitor_id", "question")
    @classmethod
    def validate_text(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("This field cannot be empty")

        return value


class PublicWidgetChatResponse(BaseModel):
    conversation_id: UUID
    visitor_id: str
    answer: str
    sources: list[dict[str, Any]]
