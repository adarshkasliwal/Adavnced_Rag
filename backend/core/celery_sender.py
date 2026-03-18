"""Lightweight Celery app used only for dispatching tasks from the backend.

The actual task implementations live in the worker container. This module
just configures a Celery app pointing at the same Redis broker so that
the backend can send tasks without importing worker code.
"""
from celery import Celery

from core.config import settings

celery_sender = Celery(
    "rag_sender",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_sender.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)
