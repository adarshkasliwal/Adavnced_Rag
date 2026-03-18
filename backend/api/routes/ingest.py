"""File upload and document ingestion ingestion endpoints."""
import asyncio
import uuid
from typing import Any

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from core.config import settings
from core.exceptions import InsufficientPagesError, project_not_found_http
from db.postgres import get_pool
from services.ingestion.batch_processor import get_batch_status
from services.ingestion.pdf_processor import (
    compute_sha256,
    extract_page_count,
    validate_pdf,
)

router = APIRouter()


@router.post("/projects/{project_id}/upload", status_code=status.HTTP_202_ACCEPTED)
async def upload_documents(
    project_id: uuid.UUID,
    files: list[UploadFile] = File(...),
) -> dict[str, Any]:
    """
    Accept multiple PDF uploads, validate total pages >= 50,
    deduplicate via SHA256, and dispatch to Celery for async ingestion.
    """
    pool = get_pool()

    # 1. Verify project exists
    async with pool.acquire() as conn:
        row = await conn.fetchrow("SELECT 1 FROM projects WHERE id = $1", project_id)
        if not row:
            raise project_not_found_http(str(project_id))

    # 2. Pre-process and validate files in memory
    total_pages = 0
    valid_files = []
    
    for file in files:
        content = await file.read()
        try:
            validate_pdf(file.filename or "unknown.pdf", content)
            pages = extract_page_count(content)
            total_pages += pages
            file_hash = compute_sha256(content)
            valid_files.append(
                {
                    "filename": file.filename,
                    "content": content,
                    "pages": pages,
                    "hash": file_hash,
                }
            )
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": f"Validation failed for {file.filename}", "detail": str(exc)},
            )



    # 4. Save to DB and assign batch_id
    batch_id = uuid.uuid4()
    accepted_docs: list[uuid.UUID] = []

    async with pool.acquire() as conn:
        for vf in valid_files:
            # Check for existing document in this project
            existing = await conn.fetchrow(
                "SELECT id FROM documents WHERE project_id = $1 AND file_hash = $2",
                project_id,
                vf["hash"],
            )
            if existing:
                continue  # Skip duplicates without failing the batch
            
            # Save file to disk
            doc_id = uuid.uuid4()
            import os
            
            save_dir = f"/data/uploads/{project_id}"
            os.makedirs(save_dir, exist_ok=True)
            save_path = f"{save_dir}/{doc_id}.pdf"
            
            with open(save_path, "wb") as f:
                f.write(vf["content"])

            # Insert document record
            await conn.execute(
                """
                INSERT INTO documents (id, project_id, filename, file_hash, page_count, status, batch_id)
                VALUES ($1, $2, $3, $4, $5, 'pending', $6)
                """,
                doc_id,
                project_id,
                vf["filename"],
                vf["hash"],
                vf["pages"],
                batch_id,
            )
            accepted_docs.append(doc_id)

    if not accepted_docs:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": "All uploaded files already exist in this project"},
        )

    # 5. Dispatch async tasks to Celery via the sender app
    from core.celery_sender import celery_sender
    celery_sender.send_task(
        "celery_worker.process_batch",
        args=[str(batch_id), [str(did) for did in accepted_docs], str(project_id)],
    )

    return {
        "message": f"Successfully queued {len(accepted_docs)} documents for processing.",
        "batch_id": str(batch_id),
        "total_pages": total_pages,
        "document_ids": [str(d) for d in accepted_docs],
    }


@router.get("/batches/{batch_id}/status")
async def batch_status(batch_id: uuid.UUID) -> dict[str, Any]:
    """Poll batch processing progress."""
    return await get_batch_status(batch_id)


@router.get("/projects/{project_id}/documents")
async def list_documents(project_id: uuid.UUID) -> list[dict[str, Any]]:
    """List all ingested documents for a project."""
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, filename, page_count, status, created_at "
            "FROM documents WHERE project_id = $1 ORDER BY created_at DESC",
            project_id,
        )
        return [dict(r) for r in rows]


@router.delete("/projects/{project_id}/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_document(project_id: uuid.UUID, document_id: uuid.UUID) -> None:
    """Delete a specific document and its chunks/images."""
    pool = get_pool()
    async with pool.acquire() as conn:
        result = await conn.execute(
            "DELETE FROM documents WHERE id = $1 AND project_id = $2",
            document_id,
            project_id,
        )
        if result == "DELETE 0":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "Document not found"},
            )
    
    # Invalidate project cache since content changed
    from services.cache.redis_cache import invalidate_project_cache
    await invalidate_project_cache(project_id)
