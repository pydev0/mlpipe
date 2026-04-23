from __future__ import annotations

import asyncio
from typing import Any

from mlpipe.engine.cache import CacheManager
from mlpipe.engine.dag import get_ready_steps, topological_sort
from mlpipe.engine.runner import StepResult, run_step
from mlpipe.exceptions import StepExecutionError
from mlpipe.logging import get_logger
from mlpipe.sdk.pipeline import PipelineDefinition

logger = get_logger(__name__)


class ExecutionReport:
    def __init__(self):
        self.step_results: dict[str, StepResult] = {}
        self.failed_step: str | None = None
        self.error: Exception | None = None

    @property
    def success(self) -> bool:
        return self.failed_step is None


async def execute_pipeline(
    pipeline: PipelineDefinition,
    parameters: dict[str, Any] | None = None,
    run_id: str = "local",
    cache: CacheManager | None = None,
    cancelled: asyncio.Event | None = None,
) -> ExecutionReport:
    """Execute all steps in DAG order with max concurrency for independent steps."""
    parameters = parameters or {}
    report = ExecutionReport()
    edges = pipeline.dag_edges
    step_map = {s.name: s for s in pipeline.steps}

    # Validate DAG
    topological_sort(edges)

    completed: set[str] = set()
    running: set[str] = set()
    outputs: dict[str, Any] = {}

    logger.info("pipeline_start", pipeline=pipeline.name, run_id=run_id)

    while len(completed) < len(edges):
        if cancelled and cancelled.is_set():
            logger.info("pipeline_cancelled", pipeline=pipeline.name)
            break

        ready = get_ready_steps(edges, completed, running)
        if not ready and not running:
            break  # Shouldn't happen if DAG is valid

        async def _run(step_name: str) -> tuple[str, StepResult]:
            # Gather inputs from dependency outputs
            step_def = step_map[step_name]
            inputs = {dep: outputs.get(dep) for dep in step_def.dependencies}
            result = await run_step(
                step=step_def,
                inputs=inputs,
                parameters=parameters,
                run_id=run_id,
                cache=cache,
            )
            return step_name, result

        tasks = [asyncio.create_task(_run(name)) for name in ready]
        running.update(ready)

        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            try:
                step_name, result = task.result()
                report.step_results[step_name] = result
                outputs[step_name] = result.output
                completed.add(step_name)
                running.discard(step_name)
            except Exception as exc:
                step_name = None
                # Find which step failed
                for t_name in ready:
                    if t_name not in completed:
                        step_name = t_name
                        break
                report.failed_step = step_name or "unknown"
                report.error = exc
                logger.error("step_failed", step=report.failed_step, error=str(exc))
                # Cancel remaining tasks
                for t in tasks:
                    if not t.done():
                        t.cancel()
                return report

    logger.info("pipeline_completed", pipeline=pipeline.name, steps_run=len(completed))
    return report
