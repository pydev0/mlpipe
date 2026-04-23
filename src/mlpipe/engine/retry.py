from __future__ import annotations

import asyncio
import random
from collections.abc import Callable, Coroutine
from typing import Any, TypeVar

from mlpipe.exceptions import RetryExhaustedError
from mlpipe.logging import get_logger
from mlpipe.sdk.types import RetryPolicy

logger = get_logger(__name__)

T = TypeVar("T")


async def retry_with_backoff(
    func: Callable[..., Coroutine[Any, Any, T] | T],
    args: tuple = (),
    kwargs: dict | None = None,
    policy: RetryPolicy | None = None,
    step_name: str = "unknown",
) -> T:
    """Execute func with exponential backoff retry."""
    policy = policy or RetryPolicy()
    kwargs = kwargs or {}
    last_error: Exception | None = None

    for attempt in range(1, policy.max_attempts + 1):
        try:
            result = func(*args, **kwargs)
            if asyncio.iscoroutine(result):
                return await result
            return result  # type: ignore[return-value]
        except Exception as exc:
            last_error = exc
            if attempt == policy.max_attempts:
                break

            delay = min(
                policy.base_delay * (policy.exponential_base ** (attempt - 1)),
                policy.max_delay,
            )
            # Add jitter: +/- 25%
            delay *= 0.75 + random.random() * 0.5
            logger.warning(
                "step_retry",
                step=step_name,
                attempt=attempt,
                next_delay=round(delay, 2),
                error=str(exc),
            )
            await asyncio.sleep(delay)

    raise RetryExhaustedError(
        step_name=step_name,
        attempts=policy.max_attempts,
        last_error=last_error,  # type: ignore[arg-type]
    )
