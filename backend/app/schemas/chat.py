import uuid
from datetime import datetime
from pydantic import BaseModel


class ChatSessionCreate(BaseModel):
    knowledge_base_id: uuid.UUID
    title: str = "New Chat"


class ChatSessionResponse(BaseModel):
    id: uuid.UUID
    title: str
    knowledge_base_id: uuid.UUID
    created_at: datetime

    class Config:
        from_attributes = True


class ChatMessageCreate(BaseModel):
    content: str


class SourceCitation(BaseModel):
    document_name: str
    page_number: int | None = None
    content: str
    score: float


class ChatMessageResponse(BaseModel):
    id: uuid.UUID
    session_id: uuid.UUID
    role: str
    content: str
    sources: list[SourceCitation] | None = None
    created_at: datetime

    class Config:
        from_attributes = True
