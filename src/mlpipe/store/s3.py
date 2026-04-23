from __future__ import annotations

import boto3
from botocore.exceptions import ClientError

from mlpipe.config import get_settings
from mlpipe.exceptions import ArtifactStoreError
from mlpipe.store.base import ArtifactStore


class S3ArtifactStore(ArtifactStore):
    def __init__(
        self,
        bucket: str | None = None,
        endpoint_url: str | None = None,
        access_key: str | None = None,
        secret_key: str | None = None,
    ):
        settings = get_settings()
        self._bucket = bucket or settings.s3_bucket
        self._client = boto3.client(
            "s3",
            endpoint_url=endpoint_url or settings.s3_endpoint_url,
            aws_access_key_id=access_key or settings.s3_access_key,
            aws_secret_access_key=secret_key or settings.s3_secret_key,
        )

    def put(self, path: str, data: bytes) -> int:
        self._client.put_object(Bucket=self._bucket, Key=path, Body=data)
        return len(data)

    def get(self, path: str) -> bytes:
        try:
            resp = self._client.get_object(Bucket=self._bucket, Key=path)
            return resp["Body"].read()
        except ClientError as e:
            raise ArtifactStoreError(f"Failed to get artifact '{path}': {e}") from e

    def exists(self, path: str) -> bool:
        try:
            self._client.head_object(Bucket=self._bucket, Key=path)
            return True
        except ClientError:
            return False

    def delete(self, path: str) -> None:
        self._client.delete_object(Bucket=self._bucket, Key=path)

    def list_prefix(self, prefix: str) -> list[str]:
        paginator = self._client.get_paginator("list_objects_v2")
        keys = []
        for page in paginator.paginate(Bucket=self._bucket, Prefix=prefix):
            for obj in page.get("Contents", []):
                keys.append(obj["Key"])
        return keys
