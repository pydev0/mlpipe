from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from mlpipe.sdk.types import RetryPolicy


@dataclass
class StepDefinition:
    name: str
    func: Callable[..., Any]
    dependencies: list[str] = field(default_factory=list)
    retry_policy: RetryPolicy = field(default_factory=RetryPolicy)
    cacheable: bool = True
    timeout: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "dependencies": self.dependencies,
            "cacheable": self.cacheable,
            "retry_policy": {
                "max_attempts": self.retry_policy.max_attempts,
                "base_delay": self.retry_policy.base_delay,
                "max_delay": self.retry_policy.max_delay,
                "exponential_base": self.retry_policy.exponential_base,
            },
            "timeout": self.timeout,
        }
