from __future__ import annotations

import abc


class ArtifactStore(abc.ABC):
    """Abstract interface for artifact storage."""

    @abc.abstractmethod
    def put(self, path: str, data: bytes) -> int:
        """Store data at path. Returns size in bytes."""

    @abc.abstractmethod
    def get(self, path: str) -> bytes:
        """Retrieve data from path."""

    @abc.abstractmethod
    def exists(self, path: str) -> bool:
        """Check if an artifact exists at path."""

    @abc.abstractmethod
    def delete(self, path: str) -> None:
        """Delete artifact at path."""

    @abc.abstractmethod
    def list_prefix(self, prefix: str) -> list[str]:
        """List all artifact paths under prefix."""
