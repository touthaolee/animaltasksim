"""Celery configuration and app."""
from celery import Celery
from .config import settings

# Create Celery app
celery_app = Celery(
    "animaltasksim",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["backend.app.tasks.training"]
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=settings.DEFAULT_TIMEOUT_MINUTES * 60,
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=10,
)
