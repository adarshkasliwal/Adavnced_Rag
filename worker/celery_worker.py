"""Celery worker for asynchronous PDF batch ingestion."""
import asyncio
import os
from typing import Any
from uuid import UUID

import structlog
from celery import Celery
from celery.signals import worker_process_init, worker_process_shutdown

from core.config import settings
from db.pgvector import upsert_chunk_embedding
from db.postgres import get_pool, init_pool, close_pool
from services.ingestion.batch_processor import mark_document_status
from services.ingestion.chunker import semantic_sliding_chunk
from services.ingestion.image_handler import embed_caption, generate_image_caption
from services.ingestion.pdf_processor import extract_images_from_pdf, extract_text_pages
from services.llm.provider import embed_texts

logger = structlog.get_logger(__name__)

# Initialize Celery app
celery_app = Celery(
    "rag_worker",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)

import threading

# ── Pool initialised once per worker process ────────────────────────────────
_worker_loop: asyncio.AbstractEventLoop | None = None
_loop_lock = threading.Lock()


def get_or_create_loop() -> asyncio.AbstractEventLoop:
    global _worker_loop
    with _loop_lock:
        if _worker_loop is None:
            _worker_loop = asyncio.new_event_loop()

            def start_background_loop(loop: asyncio.AbstractEventLoop) -> None:
                asyncio.set_event_loop(loop)
                loop.run_forever()

            t = threading.Thread(target=start_background_loop, args=(_worker_loop,), daemon=True)
            t.start()

            # Initialize pool inside the running loop
            import concurrent.futures
            try:
                future = asyncio.run_coroutine_threadsafe(init_pool(), _worker_loop)
                future.result(timeout=30)
                logger.info("Worker loop initialised: pool ready")
            except Exception as e:
                logger.error("Failed to initialize database pool", error=str(e))
                raise

        return _worker_loop


@worker_process_shutdown.connect
def shutdown_worker(**kwargs: Any) -> None:
    """Close the pool cleanly when the worker process exits."""
    global _worker_loop
    if _worker_loop and not _worker_loop.is_closed():
        try:
            future = asyncio.run_coroutine_threadsafe(close_pool(), _worker_loop)
            future.result(timeout=5)
        except Exception:
            pass
        _worker_loop.call_soon_threadsafe(_worker_loop.stop)
    logger.info("Worker process shutdown: pool closed")


def run_async(coro: Any) -> Any:
    """Run a coroutine on the worker's dedicated event loop (thread-safe)."""
    loop = get_or_create_loop()
    # Schedule on the shared loop and block the Celery thread until done
    future = asyncio.run_coroutine_threadsafe(coro, loop)
    return future.result()


@celery_app.task(bind=True, max_retries=3)
def process_document(self, document_id_str: str, project_id_str: str) -> str:
    """Process a single PDF document: extract, chunk, embed, store."""
    document_id = UUID(document_id_str)
    project_id = UUID(project_id_str)

    logger.info("Starting document ingestion", document_id=str(document_id))

    async def _process() -> None:
        # Init the pool lazily — safe to call even if already initialized
        try:
            get_pool()
        except RuntimeError:
            await init_pool()
        try:
            # 1. Update status
            await mark_document_status(document_id, "processing")

            # 2. Read file from disk
            file_path = f"/data/uploads/{project_id}/{document_id}.pdf"
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"PDF not found at {file_path}")

            with open(file_path, "rb") as f:
                pdf_bytes = f.read()

            # 3. Text Extraction
            pages = extract_text_pages(pdf_bytes)

            # 4. Image Extraction & Captioning
            images = await extract_images_from_pdf(pdf_bytes, project_id, document_id)
            for img in images:
                caption = await generate_image_caption(img["image_path"])
                if caption:
                    emb = await embed_caption(caption)
                    pool = get_pool()
                    async with pool.acquire() as conn:
                        await conn.execute(
                            """
                            INSERT INTO pdf_images (document_id, project_id, page_number, image_path, caption, embedding)
                            VALUES ($1, $2, $3, $4, $5, $6::vector)
                            """,
                            document_id, project_id, img["page_number"],
                            img["image_path"], caption,
                            str(emb) if emb else None,
                        )

            # 5. Chunking & Text Embedding
            all_chunks = []
            for page in pages:
                if not page["text"]:
                    continue
                page_chunks = semantic_sliding_chunk(page["text"])
                for idx, pc in enumerate(page_chunks):
                    pc["page_number"] = page["page_number"]
                    pc["chunk_index"] = idx
                    all_chunks.append(pc)

            if all_chunks:
                texts_to_embed = [c["content"] for c in all_chunks]
                embeddings = await embed_texts(texts_to_embed)

                # 6. Store Chunks in pgvector
                for chunk, embedding in zip(all_chunks, embeddings):
                    metadata = {
                        "page_number": chunk["page_number"],
                        "chunk_index": chunk["chunk_index"],
                        "section_title": chunk.get("section_title"),
                    }
                    await upsert_chunk_embedding(
                        document_id=document_id,
                        project_id=project_id,
                        content=chunk["content"],
                        embedding=embedding,
                        chunk_index=chunk["chunk_index"],
                        page_number=chunk["page_number"],
                        metadata=metadata,
                    )

            # 7. Mark Done
            await mark_document_status(document_id, "done")
            logger.info("Document ingestion successful", document_id=str(document_id))

            # Invalidate cache for new knowledge
            from services.cache.redis_cache import invalidate_project_cache
            await invalidate_project_cache(project_id)

        except Exception as exc:
            logger.error("Document ingestion failed", document_id=str(document_id), error=str(exc))
            try:
                await mark_document_status(document_id, "failed")
            except Exception:
                pass
            raise self.retry(exc=exc, countdown=60)

    run_async(_process())
    return "done"


@celery_app.task(bind=True)
def process_batch(self, batch_id_str: str, document_ids: list[str], project_id_str: str) -> str:
    """Orchestrator task that triggers individual document processing."""
    logger.info("Starting batch ingestion", batch_id=batch_id_str, total_docs=len(document_ids))

    # Launch sub-tasks
    for doc_id in document_ids:
        process_document.delay(doc_id, project_id_str)

    return f"Dispatched {len(document_ids)} documents"
