"""Decorators for measuring execution time of functions."""
import asyncio
import functools
import time
from typing import Any, Callable

import structlog

logger = structlog.get_logger(__name__)


def timed_retrieval(stage_name: str) -> Callable:
    """
    Decorator to measure execution time of a specific retrieval stage.
    Appends the timing in milliseconds to the kwargs dict if it exists,
    or logs it explicitly.
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            start = time.perf_counter()
            result = await func(*args, **kwargs)
            duration_ms = int((time.perf_counter() - start) * 1000)
            
            logger.debug("Stage timing", stage=stage_name, duration_ms=duration_ms)
            
            # If the specific function signature accepts a mutable timings dict,
            # this is where it would be injected. Currently, we track centrally
            # in retriever.py, but this decorator is available for deeper profiling.
            
            return result
            
        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            start = time.perf_counter()
            result = func(*args, **kwargs)
            duration_ms = int((time.perf_counter() - start) * 1000)
            logger.debug("Stage timing", stage=stage_name, duration_ms=duration_ms)
            return result

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator
