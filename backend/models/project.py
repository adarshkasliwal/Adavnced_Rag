"""Pydantic models for Project domain."""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    """Request body to create a new project."""

    name: str = Field(..., min_length=1, max_length=100, description="Unique project name")
    description: Optional[str] = Field(None, max_length=500)


class ProjectUpdate(BaseModel):
    """Request body to update an existing project."""

    description: Optional[str] = Field(None, max_length=500)


class ProjectResponse(BaseModel):
    """Full project representation returned to clients."""

    id: UUID
    name: str
    description: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
