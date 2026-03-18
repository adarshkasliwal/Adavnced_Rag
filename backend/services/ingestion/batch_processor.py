"""Batch orchestration: coordinates async Celery task dispatch for PDF ingestion."""
import json
from typing import Any
from uuid import UUID

import structlog

from db.postgres import get_pool

logger = structlog.get_logger(__name__)


async def get_batch_status(batch_id: UUID) -> dict[str, Any]:
    """Query current batch ingestion progress from the documents table."""
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT status FROM documents WHERE batch_id = $1
            """,
            batch_id,
        )
        if not rows:
            return {
                "batch_id": str(batch_id),
                "total": 0,
                "completed": 0,
                "failed": 0,
                "in_progress": 0,
                "errors": [],
            }

        statuses = [r["status"] for r in rows]
        return {
            "batch_id": str(batch_id),
            "total": len(statuses),
            "completed": statuses.count("done"),
            "failed": statuses.count("failed"),
            "in_progress": statuses.count("processing") + statuses.count("pending"),
            "errors": [],
        }


async def mark_document_status(
    document_id: UUID, status: str, pool=None
) -> None:
    """Update a document's ingestion status."""
    _pool = pool or get_pool()
    async with _pool.acquire() as conn:
        await conn.execute(
            "UPDATE documents SET status = $1 WHERE id = $2",
            status,
            document_id,
        )
