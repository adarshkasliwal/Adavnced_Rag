"""pgvector store operations for chunk and image embedding search."""
import json
from typing import Any
from uuid import UUID

import numpy as np
import structlog

from db.postgres import get_pool

logger = structlog.get_logger(__name__)

# Reciprocal Rank Fusion constant
RRF_K = 60


async def upsert_chunk_embedding(
    document_id: UUID,
    project_id: UUID,
    content: str,
    embedding: list[float],
    chunk_index: int,
    page_number: int,
    metadata: dict[str, Any],
) -> UUID:
    """Insert or update a chunk with its embedding vector."""
    pool = get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO chunks
                (document_id, project_id, content, embedding, chunk_index, page_number, metadata)
            VALUES ($1, $2, $3, $4::vector, $5, $6, $7::jsonb)
            RETURNING id
            """,
            document_id,
            project_id,
            content,
            str(embedding),
            chunk_index,
            page_number,
            json.dumps(metadata),
        )
        return row["id"]


async def vector_search(
    project_id: UUID,
    query_embedding: list[float],
    top_k: int = 20,
) -> list[dict[str, Any]]:
    """Dense retrieval: cosine similarity search using pgvector."""
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT
                c.id,
                c.content,
                c.page_number,
                c.chunk_index,
                c.metadata,
                d.filename,
                d.id AS document_id,
                1 - (c.embedding <=> $2::vector) AS score
            FROM chunks c
            JOIN documents d ON d.id = c.document_id
            WHERE c.project_id = $1
            ORDER BY c.embedding <=> $2::vector
            LIMIT $3
            """,
            project_id,
            str(query_embedding),
            top_k,
        )
        return [dict(r) for r in rows]


async def fulltext_search(
    project_id: UUID,
    query: str,
    top_k: int = 20,
) -> list[dict[str, Any]]:
    """Sparse retrieval: PostgreSQL full-text search using tsvector."""
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT
                c.id,
                c.content,
                c.page_number,
                c.chunk_index,
                c.metadata,
                d.filename,
                d.id AS document_id,
                ts_rank_cd(to_tsvector('english', c.content), plainto_tsquery('english', $2)) AS score
            FROM chunks c
            JOIN documents d ON d.id = c.document_id
            WHERE c.project_id = $1
              AND to_tsvector('english', c.content) @@ plainto_tsquery('english', $2)
            ORDER BY score DESC
            LIMIT $3
            """,
            project_id,
            query,
            top_k,
        )
        return [dict(r) for r in rows]


def reciprocal_rank_fusion(
    dense_results: list[dict],
    sparse_results: list[dict],
    k: int = RRF_K,
) -> list[dict]:
    """
    Merge dense and sparse results using Reciprocal Rank Fusion.

    RRF score = Σ 1 / (k + rank_i)
    """
    scores: dict[str, float] = {}
    items: dict[str, dict] = {}

    for rank, item in enumerate(dense_results, start=1):
        chunk_id = str(item["id"])
        scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
        items[chunk_id] = item

    for rank, item in enumerate(sparse_results, start=1):
        chunk_id = str(item["id"])
        scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
        items[chunk_id] = item

    sorted_ids = sorted(scores, key=lambda x: scores[x], reverse=True)
    merged = []
    for cid in sorted_ids:
        entry = items[cid].copy()
        entry["rrf_score"] = scores[cid]
        merged.append(entry)
    return merged


async def image_vector_search(
    project_id: UUID,
    query_embedding: list[float],
    top_k: int = 2,
) -> list[dict[str, Any]]:
    """Search pdf_images by embedding similarity."""
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT
                i.id,
                i.page_number,
                i.caption,
                i.image_path,
                d.filename,
                1 - (i.embedding <=> $2::vector) AS score
            FROM pdf_images i
            JOIN documents d ON d.id = i.document_id
            WHERE i.project_id = $1
              AND i.embedding IS NOT NULL
            ORDER BY i.embedding <=> $2::vector
            LIMIT $3
            """,
            project_id,
            str(query_embedding),
            top_k,
        )
        return [dict(r) for r in rows]
