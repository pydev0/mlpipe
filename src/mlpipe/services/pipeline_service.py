from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from mlpipe.models.tables import PipelineVersion


async def register_pipeline(
    session: AsyncSession,
    name: str,
    version_hash: str,
    step_definitions: dict,
    dag_edges: dict,
) -> PipelineVersion:
    """Register a new pipeline version, or return existing if hash matches."""
    stmt = select(PipelineVersion).where(PipelineVersion.version_hash == version_hash)
    result = await session.execute(stmt)
    existing = result.scalar_one_or_none()
    if existing:
        return existing

    pv = PipelineVersion(
        id=uuid.uuid4(),
        name=name,
        version_hash=version_hash,
        step_definitions=step_definitions,
        dag_edges=dag_edges,
    )
    session.add(pv)
    await session.flush()
    return pv


async def get_pipeline(session: AsyncSession, pipeline_id: uuid.UUID) -> PipelineVersion | None:
    return await session.get(PipelineVersion, pipeline_id)


async def list_pipelines(session: AsyncSession) -> list[PipelineVersion]:
    result = await session.execute(
        select(PipelineVersion).order_by(PipelineVersion.created_at.desc())
    )
    return list(result.scalars().all())
