import uuid
import os
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.models.knowledge_base import KnowledgeBase
from app.models.document import Document
from app.models.chunk import Chunk
from app.models.chat import ChatSession, ChatMessage
from app.schemas.knowledge_base import KnowledgeBaseCreate, KnowledgeBaseResponse
from app.utils.auth import get_current_user

router = APIRouter(prefix="/knowledge-bases", tags=["knowledge-bases"])


@router.get("", response_model=list[KnowledgeBaseResponse])
async def list_knowledge_bases(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(KnowledgeBase).where(KnowledgeBase.user_id == current_user.id)
    )
    kbs = result.scalars().all()

    responses = []
    for kb in kbs:
        count_result = await db.execute(
            select(func.count()).where(Document.knowledge_base_id == kb.id)
        )
        doc_count = count_result.scalar() or 0
        resp = KnowledgeBaseResponse.model_validate(kb)
        resp.document_count = doc_count
        responses.append(resp)
    return responses


@router.post("", response_model=KnowledgeBaseResponse)
async def create_knowledge_base(
    data: KnowledgeBaseCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    kb = KnowledgeBase(
        name=data.name,
        description=data.description,
        department=data.department or current_user.department,
        user_id=current_user.id,
    )
    db.add(kb)
    await db.flush()
    await db.refresh(kb)
    resp = KnowledgeBaseResponse.model_validate(kb)
    resp.document_count = 0
    return resp


@router.get("/{kb_id}", response_model=KnowledgeBaseResponse)
async def get_knowledge_base(
    kb_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(KnowledgeBase).where(
            KnowledgeBase.id == kb_id, KnowledgeBase.user_id == current_user.id
        )
    )
    kb = result.scalar_one_or_none()
    if not kb:
        raise HTTPException(status_code=404, detail="知识库不存在")

    count_result = await db.execute(
        select(func.count()).where(Document.knowledge_base_id == kb.id)
    )
    doc_count = count_result.scalar() or 0
    resp = KnowledgeBaseResponse.model_validate(kb)
    resp.document_count = doc_count
    return resp


@router.delete("/{kb_id}")
async def delete_knowledge_base(
    kb_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(KnowledgeBase).where(
            KnowledgeBase.id == kb_id, KnowledgeBase.user_id == current_user.id
        )
    )
    kb = result.scalar_one_or_none()
    if not kb:
        raise HTTPException(status_code=404, detail="知识库不存在")

    # 获取所有关联文档，删除文件
    docs_result = await db.execute(
        select(Document).where(Document.knowledge_base_id == kb_id)
    )
    docs = docs_result.scalars().all()
    for doc in docs:
        if os.path.exists(doc.file_path):
            os.remove(doc.file_path)

    # 获取关联的会话
    sessions_result = await db.execute(
        select(ChatSession).where(ChatSession.knowledge_base_id == kb_id)
    )
    session_ids = [s.id for s in sessions_result.scalars().all()]

    # 级联删除：chat_messages -> chat_sessions -> chunks -> documents -> knowledge_base
    if session_ids:
        await db.execute(delete(ChatMessage).where(ChatMessage.session_id.in_(session_ids)))
        await db.execute(delete(ChatSession).where(ChatSession.knowledge_base_id == kb_id))

    doc_ids = [doc.id for doc in docs]
    if doc_ids:
        await db.execute(delete(Chunk).where(Chunk.document_id.in_(doc_ids)))
        await db.execute(delete(Document).where(Document.knowledge_base_id == kb_id))

    await db.delete(kb)
    return {"message": "已删除"}
