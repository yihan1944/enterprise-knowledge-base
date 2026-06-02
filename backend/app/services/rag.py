"""RAG pipeline — orchestrate query rewrite, retrieval, reranking, and generation."""

import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.chat import SourceCitation
from app.models.knowledge_base import KnowledgeBase
from app.services.retriever import hybrid_search
from app.services.llm import generate_answer, rewrite_query, check_relevance, OFF_TOPIC_RESPONSE
from app.config import get_settings

settings = get_settings()


async def rag_pipeline(
    query: str,
    knowledge_base_id: uuid.UUID,
    conversation_history: list[dict] | None = None,
    db: AsyncSession = None,
) -> tuple[str, list[SourceCitation]]:
    """Full RAG pipeline.

    Returns:
        (answer, sources)
    """
    # Step 0: Get knowledge base info
    kb_result = await db.execute(
        select(KnowledgeBase).where(KnowledgeBase.id == knowledge_base_id)
    )
    kb = kb_result.scalar_one_or_none()
    kb_description = kb.description if kb else ""

    # Step 1: Check if query is related to the knowledge base
    is_related = await check_relevance(query, kb_description)
    if not is_related:
        return OFF_TOPIC_RESPONSE, []

    # Step 2: Query rewrite
    rewritten_query = await rewrite_query(query, conversation_history)

    # Step 3: Retrieve
    results = await hybrid_search(rewritten_query, knowledge_base_id, db)

    # Step 4: Answer Guard — check if we have relevant results
    if not results:
        return "知识库中未找到相关内容。", []

    # Filter by relevance threshold
    relevant_results = [r for r in results if r["score"] >= settings.relevance_threshold]
    if not relevant_results:
        return "知识库中未找到相关内容。", []

    # Step 5: Build context and sources
    context_parts = []
    sources = []
    for i, r in enumerate(relevant_results):
        context_parts.append(f"[{i+1}] {r['content']}")
        sources.append(
            SourceCitation(
                document_name=r["document_name"],
                page_number=r.get("page_number"),
                content=r["content"][:300],
                score=r["score"],
            )
        )

    context = "\n\n".join(context_parts)

    # Step 6: Generate answer
    answer = await generate_answer(query, context, conversation_history)

    return answer, sources
