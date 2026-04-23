from __future__ import annotations

import time
from typing import Any

from mlpipe.engine.cache import CacheManager, compute_cache_key
from mlpipe.engine.retry import retry_with_backoff
from mlpipe.logging import get_logger
from mlpipe.sdk.context import StepContext
from mlpipe.sdk.step import StepDefinition

logger = get_logger(__name__)


class StepResult:
    def __init__(
        self,
        output: Any,
        context: StepContext,
        duration: float,
        cache_hit: bool,
        attempt: int,
    ):
        self.output = output
        self.context = context
        self.duration = duration
        self.cache_hit = cache_hit
        self.attempt = attempt


async def run_step(
    step: StepDefinition,
    inputs: dict[str, Any],
    parameters: dict[str, Any],
    run_id: str,
    cache: CacheManager | None = None,
) -> StepResult:
    """Execute a single step with caching and retry."""
    ctx = StepContext(step_name=step.name, run_id=run_id, parameters=parameters)
    cache_key = compute_cache_key(step.name, inputs, parameters)

    # Check cache
    if step.cacheable and cache is not None:
        cached = cache.get(cache_key)
        if cached is not None:
            logger.info("step_cache_hit", step=step.name)
            return StepResult(
                output=cached.get("output"),
                context=ctx,
                duration=0.0,
                cache_hit=True,
                attempt=0,
            )

    # Execute with retry
    start = time.monotonic()
    attempt_count = 0

    async def _execute() -> Any:
        nonlocal attempt_count
        attempt_count += 1
        return step.func(ctx, **inputs)

    output = await retry_with_backoff(
        _execute,
        policy=step.retry_policy,
        step_name=step.name,
    )
    duration = time.monotonic() - start

    # Store in cache
    if step.cacheable and cache is not None:
        cache.put(cache_key, {"output": output})

    logger.info(
        "step_completed",
        step=step.name,
        duration=round(duration, 3),
        attempt=attempt_count,
    )
    return StepResult(
        output=output,
        context=ctx,
        duration=duration,
        cache_hit=False,
        attempt=attempt_count,
    )
