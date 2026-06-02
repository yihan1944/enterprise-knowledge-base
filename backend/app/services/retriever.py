"""Hybrid retriever — vector search + keyword search (BM25)."""

import uuid
from sqlalchemy import select, text, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chunk import Chunk
from app.models.document import Document
from app.services.embedder import embed_query
from app.config import get_settings

settings = get_settings()


async def hybrid_search(
    query: str,
    knowledge_base_id: uuid.UUID,
    db: AsyncSession,
    top_k: int | None = None,
) -> list[dict]:
    """Hybrid search: vector similarity + BM25 keyword ranking.

    Returns list of {content, document_name, page_number, score}.
    """
    top_k = top_k or settings.top_k

    # Get embedding for query
    query_embedding = embed_query(query)

    # Vector search using pgvector cosine similarity
    vector_results = await _vector_search(query, query_embedding, knowledge_base_id, db, top_k * 2)

    # BM25 keyword search using PostgreSQL full-text search
    bm25_results = await _bm25_search(query, knowledge_base_id, db, top_k * 2)

    # Merge results with reciprocal rank fusion
    merged = _merge_results(vector_results, bm25_results, top_k)

    return merged


async def _vector_search(
    query: str,
    query_embedding: list[float],
    knowledge_base_id: uuid.UUID,
    db: AsyncSession,
    limit: int,
) -> list[dict]:
    """Vector similarity search using pgvector."""
    # Convert embedding to pgvector format
    embedding_str = "[" + ",".join(str(x) for x in query_embedding) + "]"

    stmt = text("""
        SELECT c.content, c.metadata, d.filename,
               1 - (c.embedding <=> CAST(:embedding AS vector)) AS score
        FROM chunks c
        JOIN documents d ON c.document_id = d.id
        WHERE d.knowledge_base_id = CAST(:kb_id AS uuid) AND d.status = 'ready'
        ORDER BY c.embedding <=> CAST(:embedding AS vector)
        LIMIT CAST(:limit AS integer)
    """)

    result = await db.execute(
        stmt,
        {"embedding": embedding_str, "kb_id": str(knowledge_base_id), "limit": limit},
    )

    rows = result.fetchall()
    return [
        {
            "content": row[0],
            "page_number": row[1].get("page_number", 1) if row[1] else 1,
            "document_name": row[2],
            "score": float(row[3]),
        }
        for row in rows
    ]


async def _bm25_search(
    query: str,
    knowledge_base_id: uuid.UUID,
    db: AsyncSession,
    limit: int,
) -> list[dict]:
    """BM25-style keyword search using PostgreSQL full-text search."""
    # Simple approach: use ILIKE for keyword matching with scoring
    # For a more sophisticated BM25, we'd use ts_rank with tsvector
    keywords = [kw.strip() for kw in query.split() if kw.strip()]
    if not keywords:
        return []

    # Build a score based on keyword matches
    conditions = " OR ".join([f"c.content ILIKE :kw_{i}" for i in range(len(keywords))])
    params = {"kb_id": str(knowledge_base_id), "limit": limit}
    for i, kw in enumerate(keywords):
        params[f"kw_{i}"] = f"%{kw}%"

    stmt = text(f"""
        SELECT c.content, c.metadata, d.filename, 0.5 AS score
        FROM chunks c
        JOIN documents d ON c.document_id = d.id
        WHERE d.knowledge_base_id = CAST(:kb_id AS uuid) AND d.status = 'ready'
          AND ({conditions})
        LIMIT CAST(:limit AS integer)
    """)

    result = await db.execute(stmt, params)
    rows = result.fetchall()

    return [
        {
            "content": row[0],
            "page_number": row[1].get("page_number", 1) if row[1] else 1,
            "document_name": row[2],
            "score": float(row[3]),
        }
        for row in rows
    ]


def _merge_results(
    vector_results: list[dict],
    bm25_results: list[dict],
    top_k: int,
) -> list[dict]:
    """Merge results using Reciprocal Rank Fusion (RRF)."""
    k = 60  # RRF constant

    scores: dict[str, float] = {}
    content_map: dict[str, dict] = {}

    for rank, r in enumerate(vector_results):
        key = r["content"][:100]  # Use content prefix as key
        scores[key] = scores.get(key, 0) + 1 / (k + rank + 1)
        content_map[key] = r

    for rank, r in enumerate(bm25_results):
        key = r["content"][:100]
        scores[key] = scores.get(key, 0) + 1 / (k + rank + 1)
        if key not in content_map:
            content_map[key] = r

    # Sort by RRF score
    sorted_keys = sorted(scores.keys(), key=lambda k: scores[k], reverse=True)

    results = []
    for key in sorted_keys[:top_k]:
        r = content_map[key]
        r["score"] = scores[key]
        results.append(r)

    return results
