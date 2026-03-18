"""Semantic cache manager using RedisVL."""
import json
from typing import Any, Optional
from uuid import UUID

import structlog
from redisvl.index import SearchIndex
from redisvl.query import VectorQuery
from redisvl.schema import IndexSchema

from core.config import settings
from services.cache.redis_cache import get_redis
from services.llm.provider import embed_texts

logger = structlog.get_logger(__name__)


# Define the schema for semantic caching
schema_dict = {
    "index": {
        "name": "rag_semantic_cache",
        "prefix": "rag:semantic",
        "storage_type": "hash",
    },
    "fields": [
        {"name": "project_id", "type": "tag"},
        {"name": "original_query", "type": "text"},
        {"name": "response_payload", "type": "text"},
        {
            "name": "query_embedding",
            "type": "vector",
            "attrs": {
                "dims": 3072,
                "distance_metric": "cosine",
                "algorithm": "flat",
                "datatype": "float32",
            },
        },
    ],
}

_semantic_index: Optional[SearchIndex] = None


async def _get_index() -> SearchIndex:
    """Initialize and return the RedisVL SearchIndex."""
    global _semantic_index
    if _semantic_index is None:
        schema = IndexSchema.from_dict(schema_dict)
        client = get_redis()
        _semantic_index = SearchIndex(schema, redis_client=client)
        # Create index if it doesn't exist; ignore if it does
        try:
            await _semantic_index.create(overwrite=False)
            logger.info("Semantic cache index initialized")
        except Exception as exc:
            logger.warning("Index creation issue (might already exist)", error=str(exc))
    return _semantic_index


async def get_semantic_cache(
    project_id: UUID,
    query_embedding: list[float],
) -> Optional[dict[str, Any]]:
    """
    Level 2: Semantic Cache.
    Searches Redis for a previously answered query with high cosine similarity.
    """
    try:
        index = await _get_index()
        # Find the single most similar cached query
        query = VectorQuery(
            vector=query_embedding,
            vector_field_name="query_embedding",
            return_fields=["project_id", "original_query", "response_payload", "vector_distance"],
            num_results=1,
            # Filter by project_id to ensure isolation
            filter_expression=(
                f"@project_id:{{{str(project_id)}}}"
            )
        )

        results = await index.query(query)
        if not results:
            return None

        # Check similarity threshold (Redis VL returns distance, so score = 1 - distance)
        best = results[0]
        distance = float(best.get("vector_distance", 1.0))
        similarity = 1.0 - distance

        if similarity >= settings.semantic_cache_threshold:
            logger.info(
                "Semantic cache hit",
                project_id=str(project_id),
                similarity=similarity,
                original_query=best.get("original_query"),
            )
            payload = json.loads(str(best["response_payload"]))
            payload["cache_status"] = "SEMANTIC-HIT"
            return payload

    except Exception as exc:
        logger.warning("Semantic cache GET failed", error=str(exc))

    return None


async def set_semantic_cache(
    project_id: UUID,
    query: str,
    query_embedding: list[float],
    response: dict[str, Any],
) -> None:
    """Save a response to the semantic cache."""
    try:
        index = await _get_index()
        data = {
            "project_id": str(project_id),
            "original_query": query,
            "response_payload": json.dumps(response),
            "query_embedding": query_embedding,
        }
        # RedisVL loads into hashes
        await index.load([data])
        # Note: RedisVL load() doesn't auto-expire by default without TTL setup,
        # but manual expiration can be added per key if required.
    except Exception as exc:
        logger.warning("Semantic cache SET failed", error=str(exc))


async def clear_semantic_cache(project_id: UUID) -> None:
    """Remove all semantic cache entries for a specific project."""
    try:
        client = get_redis()
        # Find all keys belonging to this project in the semantic cache
        # Note: In production, secondary index drop/rebuild or Lua script is better
        keys = await client.keys("rag:semantic:*")
        to_delete = []
        for key in keys:
            pid = await client.hget(key, "project_id")
            if pid == str(project_id):
                to_delete.append(key)

        if to_delete:
            await client.delete(*to_delete)
    except Exception as exc:
        logger.error("Failed to clear semantic cache", error=str(exc))
