from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from mlpipe.exceptions import RunAlreadyTerminalError, RunNotFoundError
from mlpipe.models.tables import Run, RunStatus, StepExecution, StepStatus


async def create_run(
    session: AsyncSession,
    pipeline_version_id: uuid.UUID,
    parameters: dict | None = None,
) -> Run:
    run = Run(
        id=uuid.uuid4(),
        pipeline_version_id=pipeline_version_id,
        status=RunStatus.PENDING,
        parameters=parameters,
    )
    session.add(run)
    await session.flush()
    return run


async def get_run(session: AsyncSession, run_id: uuid.UUID) -> Run:
    stmt = (
        select(Run)
        .options(selectinload(Run.step_executions).selectinload(StepExecution.artifacts))
        .where(Run.id == run_id)
    )
    result = await session.execute(stmt)
    run = result.scalar_one_or_none()
    if not run:
        raise RunNotFoundError(f"Run {run_id} not found")
    return run


async def update_run_status(
    session: AsyncSession,
    run_id: uuid.UUID,
    status: RunStatus,
    error_message: str | None = None,
) -> Run:
    run = await session.get(Run, run_id)
    if not run:
        raise RunNotFoundError(f"Run {run_id} not found")
    run.status = status
    if status == RunStatus.RUNNING and run.started_at is None:
        run.started_at = datetime.now(timezone.utc)
    if status in (RunStatus.COMPLETED, RunStatus.FAILED, RunStatus.CANCELLED):
        run.finished_at = datetime.now(timezone.utc)
    if error_message:
        run.error_message = error_message
    await session.flush()
    return run


async def cancel_run(session: AsyncSession, run_id: uuid.UUID) -> Run:
    run = await get_run(session, run_id)
    terminal = {RunStatus.COMPLETED, RunStatus.FAILED, RunStatus.CANCELLED}
    if run.status in terminal:
        raise RunAlreadyTerminalError(f"Run {run_id} is already {run.status.value}")
    run.status = RunStatus.CANCELLED
    run.finished_at = datetime.now(timezone.utc)
    # Cancel pending steps
    for step_exec in run.step_executions:
        if step_exec.status in (StepStatus.PENDING, StepStatus.RUNNING):
            step_exec.status = StepStatus.CANCELLED
    await session.flush()
    return run


async def list_runs(
    session: AsyncSession,
    pipeline_version_id: uuid.UUID | None = None,
    limit: int = 50,
) -> list[Run]:
    stmt = select(Run).order_by(Run.created_at.desc()).limit(limit)
    if pipeline_version_id:
        stmt = stmt.where(Run.pipeline_version_id == pipeline_version_id)
    result = await session.execute(stmt)
    return list(result.scalars().all())
