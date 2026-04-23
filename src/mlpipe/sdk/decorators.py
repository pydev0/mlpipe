from __future__ import annotations

from collections.abc import Callable
from typing import Any

from mlpipe.sdk.pipeline import PipelineDefinition
from mlpipe.sdk.step import StepDefinition
from mlpipe.sdk.types import RetryPolicy


def step(
    name: str | None = None,
    dependencies: list[str] | None = None,
    retry: RetryPolicy | None = None,
    cacheable: bool = True,
    timeout: float | None = None,
) -> Callable:
    """Decorator to mark a function as a pipeline step."""

    def decorator(func: Callable[..., Any]) -> StepDefinition:
        step_name = name or func.__name__
        return StepDefinition(
            name=step_name,
            func=func,
            dependencies=dependencies or [],
            retry_policy=retry or RetryPolicy(),
            cacheable=cacheable,
            timeout=timeout,
        )

    return decorator


def pipeline(
    name: str | None = None,
) -> Callable:
    """Decorator to collect steps into a PipelineDefinition."""

    def decorator(func: Callable[..., list[StepDefinition]]) -> PipelineDefinition:
        pipe_name = name or func.__name__
        steps = func()
        defn = PipelineDefinition(name=pipe_name)
        for s in steps:
            defn.add_step(s)
        defn.validate()
        return defn

    return decorator
