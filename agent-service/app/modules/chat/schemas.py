from uuid import UUID
from typing import Any
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Chat request"""
    thread_id: UUID
    message: str = Field(min_length=1)
    message: str | None = Field(default=None, min_length=1)
    decision: dict[str, Any] | None = None


