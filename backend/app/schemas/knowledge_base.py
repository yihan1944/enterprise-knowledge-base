import uuid
from datetime import datetime
from pydantic import BaseModel


class KnowledgeBaseCreate(BaseModel):
    name: str
    description: str = ""
    department: str = ""


class KnowledgeBaseResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: str
    department: str
    user_id: uuid.UUID
    created_at: datetime
    document_count: int = 0

    class Config:
        from_attributes = True
