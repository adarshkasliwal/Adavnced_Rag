"""Chat endpoints driving the complete RAG + Cache pipeline."""
import time
import uuid

import structlog
from fastapi import APIRouter, HTTPException, status
from fastapi.responses import JSONResponse

from core.exceptions import project_not_found_http
from db.postgres import get_pool
from models.chat import ChatHistoryEntry, ChatRequest, ChatResponse, RetrievalTiming
from services.cache.cache_manager import get_semantic_cache, set_semantic_cache
from services.cache.redis_cache import get_exact_cache, set_exact_cache
from services.llm.provider import chat_completion, embed_texts
from services.rag.context_builder import build_context, build_final_prompt
from services.rag.retriever import retrieve

logger = structlog.get_logger(__name__)
router = APIRouter()


async def get_history(project_id: uuid.UUID, session_id: str) -> list[dict]:
    """Fetch recent chat history for a specific session."""
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT role, content
            FROM chat_history
            WHERE project_id = $1 AND session_id = $2
            ORDER BY created_at ASC
            LIMIT 20
            """,
            project_id,
            session_id,
        )
        return [dict(r) for r in rows]


async def save_interaction(
    project_id: uuid.UUID,
    session_id: str,
    query: str,
    answer: str,
    sources: list[dict],
    timing_ms: int,
) -> None:
    """Save user query and AI response to the database."""
    pool = get_pool()
    import json

    async with pool.acquire() as conn:
        # Save user message
        await conn.execute(
            """
            INSERT INTO chat_history (project_id, session_id, role, content)
            VALUES ($1, $2, 'user', $3)
            """,
            project_id,
            session_id,
            query,
        )
        # Save AI response with retrieval metrics
        await conn.execute(
            """
            INSERT INTO chat_history (project_id, session_id, role, content, sources, retrieval_ms)
            VALUES ($1, $2, 'assistant', $3, $4::jsonb, $5)
            """,
            project_id,
            session_id,
            answer,
            json.dumps(sources),
            timing_ms,
        )


@router.post("/projects/{project_id}/chat", response_model=ChatResponse)
async def chat(project_id: uuid.UUID, request: ChatRequest) -> JSONResponse:
    """
    Main RAG Chat endpoint.
    1. Check Exact / Semantic Cache
    2. Retrieve (Dense, Sparse, RRF, Rerank)
    3. Assemble Context & Generate
    4. Save to Cache & History
    """
    pool = get_pool()
    # Ensure project exists
    async with pool.acquire() as conn:
        if not await conn.fetchrow("SELECT 1 FROM projects WHERE id = $1", project_id):
            raise project_not_found_http(str(project_id))

    timing = RetrievalTiming()

    # ── 1. Cache Check ──────────────────────────────────────────────────
    # Exact cache
    cached_exact = await get_exact_cache(project_id, request.query)
    if cached_exact:
        headers = {"X-Cache": "HIT"}
        return JSONResponse(content=cached_exact, headers=headers)

    # Embed query for semantic cache & vector search
    t0 = time.perf_counter()
    query_embeddings = await embed_texts([request.query])
    query_embedding = query_embeddings[0]
    
    # We attribute initial query embedding time to query_expansion for now
    timing.query_expansion_ms += int((time.perf_counter() - t0) * 1000)

    # Semantic cache
    cached_semantic = await get_semantic_cache(project_id, query_embedding)
    if cached_semantic:
        headers = {"X-Cache": "SEMANTIC-HIT"}
        return JSONResponse(content=cached_semantic, headers=headers)

    # ── 2. RAG Retrieval Pipeline ────────────────────────────────────────
    chunks, images, retrieval_timing = await retrieve(
        query=request.query,
        project_id=project_id,
        top_k=20,
        top_k_rerank=5,
    )
    
    # Merge timing details
    timing.query_expansion_ms += retrieval_timing.get("query_expansion_ms", 0)
    timing.vector_search_ms = retrieval_timing.get("vector_search_ms", 0)
    timing.fulltext_search_ms = retrieval_timing.get("fulltext_search_ms", 0)
    timing.reranking_ms = retrieval_timing.get("reranking_ms", 0)

    # ── 3. Generation ───────────────────────────────────────────────────
    history = await get_history(project_id, request.session_id)
    
    t0 = time.perf_counter()
    context_str, sources = await build_context(
        query=request.query,
        chunks=chunks,
        image_results=images,
        history=history,
    )
    
    messages = build_final_prompt(request.query, context_str, history)
    answer = await chat_completion(messages)
    timing.llm_generation_ms = int((time.perf_counter() - t0) * 1000)

    # Calculate total timing
    timing.total_ms = (
        timing.query_expansion_ms
        + timing.vector_search_ms
        + timing.fulltext_search_ms
        + timing.reranking_ms
        + timing.llm_generation_ms
    )

    response_data = ChatResponse(
        answer=answer,
        sources=sources,
        timing=timing,
        cache_status="MISS",
        session_id=request.session_id,
    ).model_dump()

    # ── 4. Save State & Return ──────────────────────────────────────────
    # Save to history
    await save_interaction(
        project_id=project_id,
        session_id=request.session_id,
        query=request.query,
        answer=answer,
        sources=sources,
        timing_ms=timing.total_ms,
    )

    # Update caches
    await set_exact_cache(project_id, request.query, response_data)
    await set_semantic_cache(project_id, request.query, query_embedding, response_data)

    return JSONResponse(content=response_data, headers={"X-Cache": "MISS"})


@router.get("/projects/{project_id}/history", response_model=list[ChatHistoryEntry])
async def list_chat_history(project_id: uuid.UUID, session_id: str) -> list[ChatHistoryEntry]:
    """Retrieve structured chat history for the UI."""
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT * FROM chat_history
            WHERE project_id = $1 AND session_id = $2
            ORDER BY created_at ASC
            """,
            project_id,
            session_id,
        )
        return [ChatHistoryEntry.model_validate(dict(r)) for r in rows]


@router.delete("/projects/{project_id}/history", status_code=status.HTTP_204_NO_CONTENT)
async def clear_chat_history(project_id: uuid.UUID, session_id: str) -> None:
    """Delete a specific chat session's history."""
    pool = get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            "DELETE FROM chat_history WHERE project_id = $1 AND session_id = $2",
            project_id,
            session_id,
        )
