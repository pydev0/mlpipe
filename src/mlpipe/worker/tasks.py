from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from mlpipe.config import get_settings
from mlpipe.engine.cache import CacheManager
from mlpipe.engine.dag import get_ready_steps
from mlpipe.engine.runner import run_step
from mlpipe.logging import get_logger
from mlpipe.models.tables import (
    Artifact,
    PipelineVersion,
    Run,
    RunStatus,
    StepExecution,
    StepStatus,
)
from mlpipe.sdk.step import StepDefinition
from mlpipe.sdk.types import RetryPolicy
from mlpipe.store.s3 import S3ArtifactStore
from mlpipe.worker.app import celery_app

logger = get_logger(__name__)


def _get_sync_session() -> Session:
    settings = get_settings()
    engine = create_engine(settings.database_url_sync)
    return Session(engine)


def _rebuild_step_definitions(step_defs: dict, dag_edges: dict) -> list[StepDefinition]:
    """Rebuild StepDefinition objects from stored JSON (without func)."""
    steps = []
    for name, defn in step_defs.items():
        rp = defn.get("retry_policy", {})
        steps.append(StepDefinition(
            name=name,
            func=lambda ctx, **kw: None,  # Placeholder — actual func not stored in DB
            dependencies=dag_edges.get(name, []),
            retry_policy=RetryPolicy(
                max_attempts=rp.get("max_attempts", 3),
                base_delay=rp.get("base_delay", 1.0),
                max_delay=rp.get("max_delay", 60.0),
                exponential_base=rp.get("exponential_base", 2.0),
            ),
            cacheable=defn.get("cacheable", True),
            timeout=defn.get("timeout"),
        ))
    return steps


@celery_app.task(bind=True, name="mlpipe.execute_run")
def execute_run_task(self, run_id: str) -> dict:
    """Celery task that executes a pipeline run."""
    logger.info("execute_run_start", run_id=run_id)
    session = _get_sync_session()

    try:
        run = session.get(Run, uuid.UUID(run_id))
        if not run:
            return {"status": "error", "message": f"Run {run_id} not found"}

        pv = session.get(PipelineVersion, run.pipeline_version_id)
        if not pv:
            return {"status": "error", "message": "Pipeline version not found"}

        # Mark running
        run.status = RunStatus.RUNNING
        run.started_at = datetime.now(timezone.utc)
        session.commit()

        step_defs = _rebuild_step_definitions(pv.step_definitions, pv.dag_edges)
        step_map = {s.name: s for s in step_defs}
        edges = pv.dag_edges

        # Create step execution records
        step_exec_map: dict[str, StepExecution] = {}
        for name in edges:
            se = StepExecution(
                id=uuid.uuid4(),
                run_id=run.id,
                step_name=name,
                status=StepStatus.PENDING,
            )
            session.add(se)
            step_exec_map[name] = se
        session.commit()

        # Execute in DAG order (synchronous for Celery worker)
        completed: set[str] = set()
        outputs: dict[str, object] = {}
        cache = CacheManager()
        store = S3ArtifactStore()

        while len(completed) < len(edges):
            ready = get_ready_steps(edges, completed, running=set())
            if not ready:
                break

            for step_name in ready:
                # Refresh run status for cancellation
                session.refresh(run)
                if run.status == RunStatus.CANCELLED:
                    logger.info("run_cancelled_mid_execution", run_id=run_id)
                    return {"status": "cancelled"}

                se = step_exec_map[step_name]
                se.status = StepStatus.RUNNING
                se.started_at = datetime.now(timezone.utc)
                session.commit()

                try:
                    step_def = step_map[step_name]
                    inputs = {dep: outputs.get(dep) for dep in step_def.dependencies}
                    result = asyncio.run(
                        run_step(step_def, inputs, run.parameters or {}, run_id, cache)
                    )

                    se.status = StepStatus.COMPLETED
                    se.finished_at = datetime.now(timezone.utc)
                    se.duration_seconds = result.duration
                    se.cache_hit = result.cache_hit
                    se.attempt = result.attempt
                    se.metrics = result.context.metrics or None

                    # Save artifacts
                    for art in result.context.artifacts:
                        storage_path = f"runs/{run_id}/{se.id}/{art.name}"
                        size = store.put(storage_path, art.data)
                        artifact = Artifact(
                            id=uuid.uuid4(),
                            step_execution_id=se.id,
                            name=art.name,
                            artifact_type="output",
                            storage_path=storage_path,
                            size_bytes=size,
                            content_hash=None,
                        )
                        session.add(artifact)

                    outputs[step_name] = result.output
                    completed.add(step_name)
                    session.commit()

                except Exception as exc:
                    se.status = StepStatus.FAILED
                    se.finished_at = datetime.now(timezone.utc)
                    se.error_message = str(exc)
                    run.status = RunStatus.FAILED
                    run.finished_at = datetime.now(timezone.utc)
                    run.error_message = f"Step '{step_name}' failed: {exc}"
                    session.commit()
                    logger.error("step_failed", step=step_name, error=str(exc))
                    return {"status": "failed", "error": str(exc)}

        run.status = RunStatus.COMPLETED
        run.finished_at = datetime.now(timezone.utc)
        session.commit()
        logger.info("execute_run_completed", run_id=run_id)
        return {"status": "completed"}

    except Exception as exc:
        logger.error("execute_run_error", run_id=run_id, error=str(exc))
        try:
            if run:
                run.status = RunStatus.FAILED
                run.finished_at = datetime.now(timezone.utc)
                run.error_message = str(exc)
                session.commit()
        except Exception:
            pass
        return {"status": "error", "message": str(exc)}
    finally:
        session.close()
