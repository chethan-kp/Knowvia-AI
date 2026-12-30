from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class BusinessCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    website_url: HttpUrl | None = None


class BusinessUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    website_url: HttpUrl | None = None


class BusinessResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    website_url: str | None
    is_active: bool
    created_at: datetime