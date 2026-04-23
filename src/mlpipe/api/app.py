from __future__ import annotations

from fastapi import FastAPI

from mlpipe.api.middleware import ErrorHandlerMiddleware, RequestIdMiddleware
from mlpipe.api.v1 import health, pipelines, runs
from mlpipe.config import get_settings
from mlpipe.logging import setup_logging


def create_app() -> FastAPI:
    setup_logging()
    settings = get_settings()

    app = FastAPI(
        title="MLPipe",
        description="Production-grade ML Pipeline Engine",
        version="0.1.0",
    )

    # Middleware (order matters — outermost first)
    app.add_middleware(RequestIdMiddleware)
    app.add_middleware(ErrorHandlerMiddleware)

    # Routes
    prefix = settings.api_prefix
    app.include_router(health.router, prefix=prefix)
    app.include_router(pipelines.router, prefix=prefix)
    app.include_router(runs.router, prefix=prefix)

    return app
