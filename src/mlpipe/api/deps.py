from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from mlpipe.database import get_session
from mlpipe.store.base import ArtifactStore
from mlpipe.store.s3 import S3ArtifactStore

DbSession = Annotated[AsyncSession, Depends(get_session)]

_store: ArtifactStore | None = None


def get_artifact_store() -> ArtifactStore:
    global _store
    if _store is None:
        _store = S3ArtifactStore()
    return _store


ArtifactStoreDep = Annotated[ArtifactStore, Depends(get_artifact_store)]
