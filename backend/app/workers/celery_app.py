"""Celery application configuration."""

from celery import Celery

from app.config import settings

celery_app = Celery(
    "research_document_pipeline",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.workers.tasks"],
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=settings.CELERY_TASK_TIMEOUT,
    task_soft_time_limit=settings.CELERY_TASK_TIMEOUT - 60,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    result_expires=3600,  # 1 hour
)

# Task routing (optional)
celery_app.conf.task_routes = {
    "app.workers.tasks.process_document_task": {"queue": "ingestion"},
    "app.workers.tasks.generate_summary_task": {"queue": "summarization"},
}
