"""Project CRUD endpoints."""
from uuid import UUID

import asyncpg
import structlog
from fastapi import APIRouter, HTTPException, status

from core.exceptions import project_not_found_http
from db.postgres import get_pool
from models.project import ProjectCreate, ProjectResponse, ProjectUpdate
from services.cache.redis_cache import invalidate_project_cache

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.post("/projects", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(project: ProjectCreate) -> ProjectResponse:
    """Create a new RAG project namespace."""
    pool = get_pool()
    try:
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                INSERT INTO projects (name, description)
                VALUES ($1, $2)
                RETURNING *
                """,
                project.name,
                project.description,
            )
            return ProjectResponse.model_validate(dict(row))
    except asyncpg.UniqueViolationError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": f"Project with name '{project.name}' already exists"},
        )
    except Exception as exc:
        logger.error("Failed to create project", error=str(exc))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "Database error during project creation"},
        )


@router.get("/projects", response_model=list[ProjectResponse])
async def list_projects() -> list[ProjectResponse]:
    """List all projects ordered by creation date."""
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT * FROM projects ORDER BY created_at DESC")
        return [ProjectResponse.model_validate(dict(row)) for row in rows]


@router.get("/projects/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: UUID) -> ProjectResponse:
    """Get project details by ID."""
    pool = get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("SELECT * FROM projects WHERE id = $1", project_id)
        if not row:
            raise project_not_found_http(str(project_id))
        return ProjectResponse.model_validate(dict(row))


@router.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(project_id: UUID) -> None:
    """Delete a project and CASCADE all associated documents, chunks, and history."""
    pool = get_pool()
    async with pool.acquire() as conn:
        result = await conn.execute("DELETE FROM projects WHERE id = $1", project_id)
        if result == "DELETE 0":
            raise project_not_found_http(str(project_id))

    # Also invalidate any cached responses
    await invalidate_project_cache(project_id)


@router.delete("/projects/{project_id}/cache", status_code=status.HTTP_204_NO_CONTENT)
async def clear_project_cache(project_id: UUID) -> None:
    """Manually clear the exact and semantic cache for a project."""
    await invalidate_project_cache(project_id)
