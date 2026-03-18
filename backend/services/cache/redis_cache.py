"""Redis exact and semantic caching implementation."""
import hashlib
import json
from typing import Any, Optional
from uuid import UUID

import structlog
from redis.asyncio import Redis

from core.config import settings
from services.llm.provider import embed_texts

logger = structlog.get_logger(__name__)

# Maintain a global Redis client instance
_redis_client: Optional[Redis] = None


def get_redis() -> Redis:
    """Get or create the async Redis client."""
    global _redis_client
    if _redis_client is None:
        _redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
    return _redis_client


def _exact_cache_key(project_id: UUID, query: str) -> str:
    """Generate a valid Redis key for the exact cache."""
    normalized_query = query.strip().lower()
    query_hash = hashlib.sha256(normalized_query.encode()).hexdigest()
    return f"rag:exact:{project_id}:{query_hash}"


async def get_exact_cache(project_id: UUID, query: str) -> Optional[dict[str, Any]]:
    """
    Level 1: Exact Match Cache.
    Checks if this exact query (case-insensitive) has been answered before.
    """
    client = get_redis()
    key = _exact_cache_key(project_id, query)
    try:
        cached = await client.get(key)
        if cached:
            logger.info("Exact cache hit", project_id=str(project_id))
            return json.loads(cached)
    except Exception as exc:
        logger.warning("Exact cache GET failed", error=str(exc))
    return None


async def set_exact_cache(project_id: UUID, query: str, response: dict[str, Any]) -> None:
    """Save a response to the exact cache."""
    client = get_redis()
    key = _exact_cache_key(project_id, query)
    try:
        await client.setex(
            name=key,
            time=settings.cache_ttl_seconds,
            value=json.dumps(response),
        )
    except Exception as exc:
        logger.warning("Exact cache SET failed", error=str(exc))


async def invalidate_project_cache(project_id: UUID) -> None:
    """
    Invalidate all cache entries for a project.
    Should be called when new documents are ingested.
    """
    client = get_redis()
    try:
        # Clear exact cache
        exact_keys = await client.keys(f"rag:exact:{project_id}:*")
        if exact_keys:
            await client.delete(*exact_keys)

        # Clear semantic cache
        from services.cache.cache_manager import clear_semantic_cache
        await clear_semantic_cache(project_id)

        logger.info("Project cache invalidated", project_id=str(project_id))
    except Exception as exc:
        logger.error("Cache invalidation failed", project_id=str(project_id), error=str(exc))
