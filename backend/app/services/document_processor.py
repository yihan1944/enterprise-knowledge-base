"""Document processing pipeline — parse, chunk, embed, and store."""

import uuid
import asyncio
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session
from app.models.document import Document, DocumentStatus
from app.models.chunk import Chunk
from app.services.document_parser import parse_document
from app.services.chunker import chunk_pages
from app.services.embedder import embed_texts


async def process_document(document_id: uuid.UUID, file_path: str, file_type: str):
    """Process a document through the full pipeline.

    This runs as a background task.
    """
    async with async_session() as db:
        try:
            # Step 1: Parsing
            await _update_status(db, document_id, DocumentStatus.parsing)
            pages = parse_document(file_path, file_type)
            if not pages:
                raise ValueError("文档解析结果为空")

            # Step 2: Chunking
            await _update_status(db, document_id, DocumentStatus.chunking)
            chunks = chunk_pages(pages)
            if not chunks:
                raise ValueError("文本切片结果为空")

            # Step 3: Embedding
            await _update_status(db, document_id, DocumentStatus.indexing)
            texts = [c["content"] for c in chunks]
            embeddings = embed_texts(texts)

            # Step 4: Store chunks with embeddings
            for chunk_data, embedding in zip(chunks, embeddings):
                chunk = Chunk(
                    document_id=document_id,
                    content=chunk_data["content"],
                    embedding=embedding,
                    metadata_=chunk_data["metadata"],
                )
                db.add(chunk)

            # Update document status and chunk count
            await db.execute(
                update(Document)
                .where(Document.id == document_id)
                .values(status=DocumentStatus.ready, chunk_count=len(chunks))
            )
            await db.commit()

        except Exception as e:
            await db.execute(
                update(Document)
                .where(Document.id == document_id)
                .values(status=DocumentStatus.failed, error_message=str(e)[:1000])
            )
            await db.commit()


async def _update_status(db: AsyncSession, document_id: uuid.UUID, status: DocumentStatus):
    await db.execute(
        update(Document).where(Document.id == document_id).values(status=status)
    )
    await db.commit()
