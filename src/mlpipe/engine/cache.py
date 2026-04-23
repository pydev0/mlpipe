from __future__ import annotations

import hashlib
import json
from typing import Any

import redis

from mlpipe.config import get_settings
from mlpipe.logging import get_logger

logger = get_logger(__name__)

_PREFIX = "mlpipe:cache:"


def compute_cache_key(step_name: str, inputs: dict[str, Any], parameters: dict[str, Any]) -> str:
    """SHA-256 of step name + sorted inputs + parameters."""
    payload = json.dumps(
        {"step": step_name, "inputs": inputs, "params": parameters},
        sort_keys=True,
        default=str,
    )
    return hashlib.sha256(payload.encode()).hexdigest()


class CacheManager:
    def __init__(self, client: redis.Redis | None = None):
        if client is not None:
            self._client = client
        else:
            settings = get_settings()
            self._client = redis.from_url(settings.redis_url, decode_responses=True)

    def get(self, cache_key: str) -> dict | None:
        raw = self._client.get(f"{_PREFIX}{cache_key}")
        if raw is None:
            return None
        logger.info("cache_hit", cache_key=cache_key)
        return json.loads(raw)

    def put(self, cache_key: str, result: dict, ttl: int = 86400 * 7) -> None:
        self._client.setex(
            f"{_PREFIX}{cache_key}",
            ttl,
            json.dumps(result, default=str),
        )
        logger.info("cache_store", cache_key=cache_key)

    def invalidate(self, cache_key: str) -> None:
        self._client.delete(f"{_PREFIX}{cache_key}")
