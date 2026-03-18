"""Middleware for tracking request processing time."""
import time

import structlog
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

logger = structlog.get_logger(__name__)


class TimingMiddleware(BaseHTTPMiddleware):
    """Adds a generic Server-Timing header for total request processing."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        start_time = time.perf_counter()
        response = await call_next(request)
        process_time = time.perf_counter() - start_time
        process_time_ms = int(process_time * 1000)
        
        response.headers["X-Process-Time-Ms"] = str(process_time_ms)
        response.headers["Server-Timing"] = f"total;dur={process_time_ms}"
        
        # Log slow requests across the API
        if process_time_ms > 5000:
            logger.warning(
                "Slow request detected",
                method=request.method,
                path=request.url.path,
                duration_ms=process_time_ms,
            )
            
        return response
