"""Advanced hybrid retriever combining dense, sparse, RRF, and image search."""
import asyncio
import time
from typing import Any
from uuid import UUID

import structlog

from db.pgvector import (
    fulltext_search,
    image_vector_search,
    reciprocal_rank_fusion,
    vector_search,
)
from services.llm.provider import embed_texts
from services.rag.query_expander import hyde_expand, multi_query_expand
from services.rag.reranker import rerank

logger = structlog.get_logger(__name__)


async def retrieve(
    query: str,
    project_id: UUID,
    top_k: int = 20,
    top_k_rerank: int = 5,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, int]]:
    """
    Full hybrid retrieval pipeline:
    1. Query expansion (HyDE + Multi-Query)
    2. Dense vector search (pgvector cosine)
    3. Sparse full-text search (tsvector)
    4. RRF fusion
    5. Cross-encoder re-ranking
    6. Image search

    Returns:
        (reranked_chunks, image_results, timing_ms_dict)
    """
    timing: dict[str, int] = {}

    # ── 1. Query Expansion ────────────────────────────────────────────────
    t0 = time.perf_counter()
    hyde_embedding, expanded_queries = await asyncio.gather(
        hyde_expand(query),
        multi_query_expand(query),
    )
    timing["query_expansion_ms"] = int((time.perf_counter() - t0) * 1000)

    # ── 2. Dense Retrieval ────────────────────────────────────────────────
    t0 = time.perf_counter()

    # Use HyDE embedding if available, otherwise embed original query
    primary_embedding = hyde_embedding or (await embed_texts([query]))[0]

    # Run parallel searches for each expanded query variant
    dense_tasks = [
        vector_search(project_id, primary_embedding, top_k)
    ]
    # Also embed and search on extra query variants (merge results)
    dense_results_list = await asyncio.gather(*dense_tasks)
    dense_results: list[dict] = []
    seen_ids: set[str] = set()
    for batch in dense_results_list:
        for item in batch:
            if str(item["id"]) not in seen_ids:
                dense_results.append(item)
                seen_ids.add(str(item["id"]))

    timing["vector_search_ms"] = int((time.perf_counter() - t0) * 1000)

    # ── 3. Sparse Retrieval ────────────────────────────────────────────────
    t0 = time.perf_counter()
    sparse_tasks = [fulltext_search(project_id, q, top_k) for q in expanded_queries]
    sparse_results_list = await asyncio.gather(*sparse_tasks)
    sparse_results: list[dict] = []
    seen_sparse_ids: set[str] = set()
    for batch in sparse_results_list:
        for item in batch:
            if str(item["id"]) not in seen_sparse_ids:
                sparse_results.append(item)
                seen_sparse_ids.add(str(item["id"]))
    timing["fulltext_search_ms"] = int((time.perf_counter() - t0) * 1000)

    # ── 4. RRF Fusion ─────────────────────────────────────────────────────
    fused = reciprocal_rank_fusion(dense_results, sparse_results)
    top_fused = fused[:top_k]

    # ── 5. Cross-Encoder Re-ranking ───────────────────────────────────────
    t0 = time.perf_counter()
    reranked = await rerank(query, top_fused, top_k=top_k_rerank)
    timing["reranking_ms"] = int((time.perf_counter() - t0) * 1000)

    # ── 6. Image Search ───────────────────────────────────────────────────
    image_results = await image_vector_search(project_id, primary_embedding, top_k=2)

    logger.info(
        "Retrieval complete",
        dense=len(dense_results),
        sparse=len(sparse_results),
        fused=len(top_fused),
        reranked=len(reranked),
        images=len(image_results),
    )
    return reranked, image_results, timing
