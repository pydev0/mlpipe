from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import text

from mlpipe.api.deps import DbSession

router = APIRouter(tags=["health"])


@router.get("/health")
async def health(session: DbSession):
    checks = {"api": "ok"}
    try:
        await session.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception:
        checks["database"] = "error"

    status = "healthy" if all(v == "ok" for v in checks.values()) else "degraded"
    return {"status": status, "checks": checks}
