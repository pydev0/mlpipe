from __future__ import annotations

import hashlib
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from mlpipe.models.tables import Artifact, StepExecution
from mlpipe.store.base import ArtifactStore


async def save_artifact(
    session: AsyncSession,
    store: ArtifactStore,
    step_execution_id: uuid.UUID,
    run_id: uuid.UUID,
    name: str,
    data: bytes,
    artifact_type: str = "output",
    metadata: dict | None = None,
) -> Artifact:
    content_hash = hashlib.sha256(data).hexdigest()
    storage_path = f"runs/{run_id}/{step_execution_id}/{name}"
    size = store.put(storage_path, data)

    artifact = Artifact(
        id=uuid.uuid4(),
        step_execution_id=step_execution_id,
        name=name,
        artifact_type=artifact_type,
        storage_path=storage_path,
        size_bytes=size,
        content_hash=content_hash,
        metadata_=metadata,
    )
    session.add(artifact)
    await session.flush()
    return artifact


async def get_artifacts_for_step(
    session: AsyncSession,
    step_execution_id: uuid.UUID,
) -> list[Artifact]:
    stmt = select(Artifact).where(Artifact.step_execution_id == step_execution_id)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_run_lineage(
    session: AsyncSession,
    run_id: uuid.UUID,
) -> list[dict]:
    """Build lineage graph: step → artifacts produced."""
    stmt = (
        select(StepExecution)
        .where(StepExecution.run_id == run_id)
        .order_by(StepExecution.started_at)
    )
    result = await session.execute(stmt)
    steps = result.scalars().all()

    lineage = []
    for step_exec in steps:
        artifacts = await get_artifacts_for_step(session, step_exec.id)
        lineage.append({
            "step_name": step_exec.step_name,
            "step_id": str(step_exec.id),
            "status": step_exec.status.value,
            "artifacts": [
                {
                    "id": str(a.id),
                    "name": a.name,
                    "type": a.artifact_type,
                    "path": a.storage_path,
                    "size_bytes": a.size_bytes,
                    "content_hash": a.content_hash,
                }
                for a in artifacts
            ],
        })
    return lineage
