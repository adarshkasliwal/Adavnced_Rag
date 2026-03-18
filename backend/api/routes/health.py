"""Health check endpoint."""
import structlog
from fastapi import APIRouter
from pydantic import BaseModel

from db.postgres import get_pool
from services.cache.redis_cache import get_redis

logger = structlog.get_logger(__name__)
router = APIRouter()


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    postgres: str
    redis: str


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Check application, database, and cache health."""
    db_status = "unhealthy"
    redis_status = "unhealthy"

    try:
        pool = get_pool()
        async with pool.acquire() as conn:
            await conn.execute("SELECT 1")
            db_status = "healthy"
    except Exception as exc:
        logger.error("Database health check failed", error=str(exc))

    try:
        client = get_redis()
        if await client.ping():
            redis_status = "healthy"
    except Exception as exc:
        logger.error("Redis health check failed", error=str(exc))

    return HealthResponse(
        status="healthy" if db_status == "healthy" and redis_status == "healthy" else "degraded",
        postgres=db_status,
        redis=redis_status,
    )
