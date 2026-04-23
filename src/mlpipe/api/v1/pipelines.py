from __future__ import annotations

import uuid

from fastapi import APIRouter

from mlpipe.api.deps import DbSession
from mlpipe.exceptions import PipelineNotFoundError
from mlpipe.schemas.pipeline import PipelineRegisterRequest, PipelineResponse
from mlpipe.services import pipeline_service

router = APIRouter(prefix="/pipelines", tags=["pipelines"])


@router.post("/", response_model=PipelineResponse, status_code=201)
async def register_pipeline(body: PipelineRegisterRequest, session: DbSession):
    pv = await pipeline_service.register_pipeline(
        session=session,
        name=body.name,
        version_hash=body.version_hash,
        step_definitions=body.step_definitions,
        dag_edges=body.dag_edges,
    )
    return pv


@router.get("/", response_model=list[PipelineResponse])
async def list_pipelines(session: DbSession):
    return await pipeline_service.list_pipelines(session)


@router.get("/{pipeline_id}", response_model=PipelineResponse)
async def get_pipeline(pipeline_id: uuid.UUID, session: DbSession):
    pv = await pipeline_service.get_pipeline(session, pipeline_id)
    if not pv:
        raise PipelineNotFoundError(f"Pipeline {pipeline_id} not found")
    return pv
