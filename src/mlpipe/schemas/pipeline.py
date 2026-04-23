from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel


class PipelineRegisterRequest(BaseModel):
    name: str
    version_hash: str
    step_definitions: dict
    dag_edges: dict[str, list[str]]


class PipelineResponse(BaseModel):
    id: uuid.UUID
    name: str
    version_hash: str
    step_definitions: dict
    dag_edges: dict
    created_at: datetime

    model_config = {"from_attributes": True}
