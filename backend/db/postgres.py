"""Async PostgreSQL connection pool management using asyncpg."""
from typing import Optional

import asyncpg
import structlog

from core.config import settings

logger = structlog.get_logger(__name__)

_pool: Optional[asyncpg.Pool] = None


async def init_pool() -> None:
    """Initialize the asyncpg connection pool with min/max sizing."""
    global _pool
    _pool = await asyncpg.create_pool(
        dsn=settings.database_url,
        min_size=5,
        max_size=20,
        command_timeout=60,
        server_settings={"application_name": "rag_backend"},
    )
    logger.info(
        "PostgreSQL pool created",
        min_size=5,
        max_size=20,
        host=settings.postgres_host,
    )


async def close_pool() -> None:
    """Gracefully close the connection pool."""
    global _pool
    if _pool:
        await _pool.close()
        _pool = None
        logger.info("PostgreSQL pool closed")


def get_pool() -> asyncpg.Pool:
    """Return the active pool; raises RuntimeError if not initialized."""
    if _pool is None:
        raise RuntimeError("Database pool not initialized. Call init_pool() first.")
    return _pool
