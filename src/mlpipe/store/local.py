from __future__ import annotations

import os
from pathlib import Path

from mlpipe.exceptions import ArtifactStoreError
from mlpipe.store.base import ArtifactStore


class LocalArtifactStore(ArtifactStore):
    def __init__(self, root_dir: str = "/tmp/mlpipe-artifacts"):
        self._root = Path(root_dir)
        self._root.mkdir(parents=True, exist_ok=True)

    def _resolve(self, path: str) -> Path:
        return self._root / path

    def put(self, path: str, data: bytes) -> int:
        full = self._resolve(path)
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_bytes(data)
        return len(data)

    def get(self, path: str) -> bytes:
        full = self._resolve(path)
        if not full.exists():
            raise ArtifactStoreError(f"Artifact not found: {path}")
        return full.read_bytes()

    def exists(self, path: str) -> bool:
        return self._resolve(path).exists()

    def delete(self, path: str) -> None:
        full = self._resolve(path)
        if full.exists():
            full.unlink()

    def list_prefix(self, prefix: str) -> list[str]:
        base = self._resolve(prefix)
        if not base.exists():
            return []
        result = []
        for root, _, files in os.walk(base):
            for f in files:
                rel = os.path.relpath(os.path.join(root, f), self._root)
                result.append(rel)
        return result
