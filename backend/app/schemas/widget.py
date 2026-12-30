from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class WidgetCreate(BaseModel):
    allowed_domains: list[str] = Field(
        default_factory=list,
        max_length=20
    )


class WidgetUpdate(BaseModel):
    allowed_domains: list[str] | None = Field(
        default=None,
        max_length=20
    )
    is_active: bool | None = None


class WidgetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    business_id: UUID
    allowed_domains: list[str]
    is_active: bool
    created_at: datetime