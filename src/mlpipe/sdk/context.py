from __future__ import annotations

from dataclasses import dataclass, field

from mlpipe.sdk.types import Artifact


@dataclass
class StepContext:
    """Passed to each step function at runtime. Allows logging artifacts and metrics."""

    step_name: str
    run_id: str
    parameters: dict = field(default_factory=dict)

    _artifacts: list[Artifact] = field(default_factory=list, init=False, repr=False)
    _metrics: dict[str, float] = field(default_factory=dict, init=False, repr=False)

    def log_artifact(self, name: str, data: bytes, **metadata: str) -> None:
        self._artifacts.append(Artifact(name=name, data=data, metadata=metadata))

    def log_metric(self, key: str, value: float) -> None:
        self._metrics[key] = value

    @property
    def artifacts(self) -> list[Artifact]:
        return list(self._artifacts)

    @property
    def metrics(self) -> dict[str, float]:
        return dict(self._metrics)
