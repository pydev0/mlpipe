from __future__ import annotations

from celery import Celery
from celery.signals import worker_init, worker_shutdown

from mlpipe.config import get_settings
from mlpipe.logging import get_logger, setup_logging

logger = get_logger(__name__)

settings = get_settings()

celery_app = Celery(
    "mlpipe",
    broker=settings.celery_broker_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)

celery_app.autodiscover_tasks(["mlpipe.worker"])


@worker_init.connect
def on_worker_init(**kwargs):
    setup_logging()
    logger.info("worker_started")


@worker_shutdown.connect
def on_worker_shutdown(**kwargs):
    logger.info("worker_shutdown")
