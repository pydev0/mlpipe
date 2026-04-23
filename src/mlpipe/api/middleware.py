from __future__ import annotations

import uuid
import time

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

import structlog

from mlpipe.exceptions import (
    MLPipeError,
    PipelineNotFoundError,
    RunAlreadyTerminalError,
    RunNotFoundError,
)


class RequestIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id)

        start = time.monotonic()
        response = await call_next(request)
        duration = time.monotonic() - start

        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time"] = f"{duration:.3f}s"

        logger = structlog.get_logger()
        await logger.ainfo(
            "http_request",
            method=request.method,
            path=request.url.path,
            status=response.status_code,
            duration=round(duration, 3),
        )
        return response


class ErrorHandlerMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        try:
            return await call_next(request)
        except (PipelineNotFoundError, RunNotFoundError) as exc:
            return JSONResponse(status_code=404, content={"detail": str(exc)})
        except RunAlreadyTerminalError as exc:
            return JSONResponse(status_code=409, content={"detail": str(exc)})
        except MLPipeError as exc:
            return JSONResponse(status_code=400, content={"detail": str(exc)})
        except Exception as exc:
            logger = structlog.get_logger()
            await logger.aerror("unhandled_error", error=str(exc), exc_info=True)
            return JSONResponse(
                status_code=500,
                content={"detail": "Internal server error"},
            )
