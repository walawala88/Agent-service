from uuid import UUID

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Chat request"""
    thread_id: UUID
    message: str = Field(min_length=1)



