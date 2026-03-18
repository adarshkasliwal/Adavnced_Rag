"""FastAPI application entrypoint for the RAG Chatbot backend."""
from contextlib import asynccontextmanager
from typing import AsyncGenerator

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.middleware.timing import TimingMiddleware
from api.routes import chat, health, ingest, projects
from core.config import settings
from core.logging import configure_logging
from db.postgres import close_pool, init_pool

configure_logging()
logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage application lifecycle: startup and shutdown."""
    logger.info("Starting RAG Chatbot backend", version="1.0.0")
    await init_pool()
    logger.info("Database pool initialized")
    yield
    logger.info("Shutting down RAG Chatbot backend")
    await close_pool()


app = FastAPI(
    title="RAG Chatbot API",
    description="Production-grade Retrieval-Augmented Generation chatbot API",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

# ── Middleware ──────────────────────────────────────────────────────────────
app.add_middleware(TimingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ─────────────────────────────────────────────────────────────────
app.include_router(health.router, tags=["Health"])
app.include_router(projects.router, prefix="/api", tags=["Projects"])
app.include_router(ingest.router, prefix="/api", tags=["Ingestion"])
app.include_router(chat.router, prefix="/api", tags=["Chat"])
