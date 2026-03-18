"""Pydantic models for Document and Chunk domain."""
from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel


class DocumentResponse(BaseModel):
    """Document returned to clients."""

    id: UUID
    project_id: UUID
    filename: str
    file_hash: str
    page_count: Optional[int]
    status: str
    batch_id: Optional[UUID]
    created_at: datetime

    model_config = {"from_attributes": True}


class BatchStatusResponse(BaseModel):
    """Batch ingestion progress summary."""

    batch_id: UUID
    total: int
    completed: int
    failed: int
    in_progress: int
    errors: list[str] = []


class ChunkMetadata(BaseModel):
    """Metadata stored alongside each text chunk."""

    page_number: int
    chunk_index: int
    section_title: Optional[str] = None
    document_id: str
    project_id: str
