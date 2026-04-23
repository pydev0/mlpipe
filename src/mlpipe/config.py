from __future__ import annotations

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    # Database
    database_url: str = "postgresql+asyncpg://mlpipe:mlpipe@localhost:5432/mlpipe"
    database_url_sync: str = "postgresql+psycopg2://mlpipe:mlpipe@localhost:5432/mlpipe"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # S3 / MinIO
    s3_endpoint_url: str = "http://localhost:9000"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin"
    s3_bucket: str = "mlpipe-artifacts"

    # Celery
    celery_broker_url: str = "redis://localhost:6379/1"

    # App
    log_level: str = "INFO"
    api_prefix: str = "/api/v1"


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
