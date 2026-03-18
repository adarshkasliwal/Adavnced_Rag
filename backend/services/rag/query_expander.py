"""HyDE and multi-query expansion for improved RAG retrieval."""
import asyncio
from typing import Optional

import structlog

from services.llm.provider import chat_completion, embed_texts
from services.llm.prompt_templates import (
    HYDE_PROMPT_TEMPLATE,
    MULTI_QUERY_PROMPT_TEMPLATE,
)

logger = structlog.get_logger(__name__)


async def hyde_expand(query: str) -> Optional[list[float]]:
    """
    Hypothetical Document Embedding (HyDE):
    1. Generate a hypothetical answer to the query using LLM.
    2. Embed the hypothetical answer.
    3. Return the embedding for dense retrieval.
    """
    try:
        prompt = HYDE_PROMPT_TEMPLATE.format(query=query)
        hypothetical_doc = await chat_completion(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500,
            temperature=0.5,
        )
        embeddings = await embed_texts([hypothetical_doc])
        logger.info("HyDE expansion completed", query=query)
        return embeddings[0]
    except Exception as exc:
        logger.error("HyDE expansion failed", error=str(exc))
        return None


async def multi_query_expand(query: str) -> list[str]:
    """
    Multi-Query Expansion:
    Generate 3 query variants using LLM to improve recall.
    Returns the original query + up to 3 variants.
    """
    try:
        prompt = MULTI_QUERY_PROMPT_TEMPLATE.format(query=query)
        response = await chat_completion(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=300,
            temperature=0.7,
        )
        variants = [line.strip() for line in response.strip().splitlines() if line.strip()]
        queries = [query] + variants[:3]
        logger.info("Multi-query expansion", original=query, variants=len(variants))
        return queries
    except Exception as exc:
        logger.error("Multi-query expansion failed", error=str(exc))
        return [query]
