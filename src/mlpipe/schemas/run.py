from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel


class RunCreateRequest(BaseModel):
    pipeline_version_id: uuid.UUID
    parameters: dict | None = None


class StepExecutionResponse(BaseModel):
    id: uuid.UUID
    step_name: str
    status: str
    cache_hit: bool | None
    attempt: int
    started_at: datetime | None
    finished_at: datetime | None
    duration_seconds: float | None
    error_message: str | None
    metrics: dict | None

    model_config = {"from_attributes": True}


class RunResponse(BaseModel):
    id: uuid.UUID
    pipeline_version_id: uuid.UUID
    status: str
    parameters: dict | None
    started_at: datetime | None
    finished_at: datetime | None
    error_message: str | None
    created_at: datetime
    step_executions: list[StepExecutionResponse] = []

    model_config = {"from_attributes": True}


class RunListResponse(BaseModel):
    id: uuid.UUID
    pipeline_version_id: uuid.UUID
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class LineageNode(BaseModel):
    step_name: str
    step_id: str
    status: str
    artifacts: list[dict]


class LineageResponse(BaseModel):
    run_id: uuid.UUID
    lineage: list[LineageNode]
