from __future__ import annotations


class MLPipeError(Exception):
    """Base exception for MLPipe."""


class DAGValidationError(MLPipeError):
    """Invalid DAG structure (cycles, missing deps)."""


class StepExecutionError(MLPipeError):
    """A step failed during execution."""

    def __init__(self, step_name: str, cause: Exception | None = None):
        self.step_name = step_name
        self.cause = cause
        super().__init__(f"Step '{step_name}' failed: {cause}")


class PipelineNotFoundError(MLPipeError):
    """Requested pipeline does not exist."""


class RunNotFoundError(MLPipeError):
    """Requested run does not exist."""


class RunAlreadyTerminalError(MLPipeError):
    """Run is already in a terminal state."""


class ArtifactStoreError(MLPipeError):
    """Failed to read/write artifact."""


class CacheError(MLPipeError):
    """Non-fatal cache lookup/write failure."""


class RetryExhaustedError(MLPipeError):
    """All retry attempts exhausted."""

    def __init__(self, step_name: str, attempts: int, last_error: Exception):
        self.step_name = step_name
        self.attempts = attempts
        self.last_error = last_error
        super().__init__(
            f"Step '{step_name}' failed after {attempts} attempts: {last_error}"
        )
