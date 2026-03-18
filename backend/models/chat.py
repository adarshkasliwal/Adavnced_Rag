"""Pydantic models for Chat domain."""
from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Incoming chat request from the client."""

    query: str = Field(..., min_length=1, max_length=4000)
    session_id: str = Field(..., min_length=1, max_length=100)


class Source(BaseModel):
    """A citation source included in a chat response."""

    filename: str
    page_number: int
    excerpt: str
    document_id: str
    chunk_id: str


class RetrievalTiming(BaseModel):
    """Timing breakdown for the RAG pipeline stages."""

    query_expansion_ms: int = 0
    vector_search_ms: int = 0
    fulltext_search_ms: int = 0
    reranking_ms: int = 0
    llm_generation_ms: int = 0
    total_ms: int = 0


class ChatResponse(BaseModel):
    """Full response returned to the client after a RAG query."""

    answer: str
    sources: list[Source] = []
    timing: RetrievalTiming
    cache_status: str = "MISS"
    session_id: str


class ChatHistoryEntry(BaseModel):
    """A single turn in the chat history."""

    id: UUID
    project_id: UUID
    session_id: str
    role: str
    content: str
    sources: list[Any] = []
    retrieval_ms: Optional[int]
    created_at: datetime

    model_config = {"from_attributes": True}
