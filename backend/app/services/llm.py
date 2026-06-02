"""LLM service — call MiMo API (OpenAI-compatible)."""

from openai import AsyncOpenAI
from app.config import get_settings

settings = get_settings()

_client: AsyncOpenAI | None = None


def get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url,
        )
    return _client


SYSTEM_PROMPT = """你是一个企业知识库助手。你的任务是根据提供的参考资料回答用户的问题。

规则：
1. 只基于提供的参考资料回答问题，不要编造信息
2. 如果参考资料中没有相关内容，直接回答"知识库中未找到相关内容"
3. 回答时要引用来源，格式为：【来源：《文档名》，第X页】
4. 回答要简洁、准确、专业
5. 使用中文回答"""


RELEVANCE_PROMPT = """判断用户的问题是否与以下主题相关。

主题：{kb_description}

如果相关，回答：RELATED
如果不相关或无法判断，回答：UNRELATED

只回答一个词，不要解释。"""


OFF_TOPIC_RESPONSE = "抱歉，我是企业知识库助手，只能回答与知识库相关的问题。您的问题似乎超出了我的知识范围，请问一些与企业制度、流程、文档相关的问题吧。"


async def generate_answer(
    query: str,
    context: str,
    conversation_history: list[dict] | None = None,
) -> str:
    """Generate an answer using the LLM with RAG context."""
    client = get_client()

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    # Add conversation history
    if conversation_history:
        for msg in conversation_history[-10:]:  # Last 10 messages
            messages.append({"role": msg["role"], "content": msg["content"]})

    # Add context and query
    user_message = f"""参考资料：
{context}

用户问题：{query}"""

    messages.append({"role": "user", "content": user_message})

    response = await client.chat.completions.create(
        model=settings.llm_model,
        messages=messages,
        temperature=0.3,
        max_tokens=2000,
    )

    return response.choices[0].message.content


async def rewrite_query(query: str, conversation_history: list[dict] | None = None) -> str:
    """Rewrite the query for better retrieval."""
    if not conversation_history:
        return query

    client = get_client()

    history_text = "\n".join(
        [f"{m['role']}: {m['content']}" for m in conversation_history[-4:]]
    )

    messages = [
        {
            "role": "system",
            "content": "你是一个查询优化助手。根据对话历史，将用户的最新问题改写为一个独立的、完整的搜索查询。只输出改写后的查询，不要解释。",
        },
        {
            "role": "user",
            "content": f"对话历史：\n{history_text}\n\n最新问题：{query}\n\n请改写为独立的搜索查询：",
        },
    ]

    response = await client.chat.completions.create(
        model=settings.llm_model,
        messages=messages,
        temperature=0.1,
        max_tokens=200,
    )

    rewritten = response.choices[0].message.content.strip()
    return rewritten if rewritten else query


async def check_relevance(query: str, kb_description: str) -> bool:
    """Check if the query is related to the knowledge base.

    Returns True if related, False if unrelated.
    """
    client = get_client()

    messages = [
        {
            "role": "system",
            "content": RELEVANCE_PROMPT.format(kb_description=kb_description or "企业内部文档"),
        },
        {"role": "user", "content": query},
    ]

    try:
        response = await client.chat.completions.create(
            model=settings.llm_model,
            messages=messages,
            temperature=0.1,
            max_tokens=500,
        )
        result = response.choices[0].message.content.strip().upper()
        # Check for RELATED but not UNRELATED
        return "RELATED" in result and "UNRELATED" not in result
    except Exception:
        # If check fails, allow the query through
        return True
