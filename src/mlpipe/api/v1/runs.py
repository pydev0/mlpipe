from __future__ import annotations

import uuid

from fastapi import APIRouter
from starlette.responses import JSONResponse

from mlpipe.api.deps import DbSession
from mlpipe.schemas.run import (
    LineageResponse,
    RunCreateRequest,
    RunListResponse,
    RunResponse,
)
from mlpipe.services import artifact_service, run_service
from mlpipe.worker.tasks import execute_run_task

router = APIRouter(prefix="/runs", tags=["runs"])


@router.post("/", response_model=RunResponse, status_code=202)
async def create_run(body: RunCreateRequest, session: DbSession):
    run = await run_service.create_run(
        session=session,
        pipeline_version_id=body.pipeline_version_id,
        parameters=body.parameters,
    )
    # Dispatch to Celery
    execute_run_task.delay(str(run.id))
    return run


@router.get("/", response_model=list[RunListResponse])
async def list_runs(
    session: DbSession,
    pipeline_version_id: uuid.UUID | None = None,
    limit: int = 50,
):
    return await run_service.list_runs(session, pipeline_version_id, limit)


@router.get("/{run_id}", response_model=RunResponse)
async def get_run(run_id: uuid.UUID, session: DbSession):
    return await run_service.get_run(session, run_id)


@router.post("/{run_id}/cancel")
async def cancel_run(run_id: uuid.UUID, session: DbSession):
    run = await run_service.cancel_run(session, run_id)
    return {"id": str(run.id), "status": run.status.value}


@router.get("/{run_id}/lineage", response_model=LineageResponse)
async def get_lineage(run_id: uuid.UUID, session: DbSession):
    lineage = await artifact_service.get_run_lineage(session, run_id)
    return LineageResponse(run_id=run_id, lineage=lineage)
