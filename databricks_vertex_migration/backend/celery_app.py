"""Celery application instance (decoupled from task definitions)."""

from celery import Celery
from backend.config import settings

celery_app = Celery(
    "vectra_worker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    worker_hijack_root_logger=False,
)

# Auto-discover tasks in backend.workers
celery_app.autodiscover_tasks(["backend.workers"])
