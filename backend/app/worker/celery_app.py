from celery import Celery

from app.core.config import get_settings

settings = get_settings()
celery_app = Celery(
    "request_queue",
    broker=settings.redis_url,
    include=["app.worker.tasks"],
)
celery_app.conf.update(
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    broker_transport_options={"visibility_timeout": 60},
)
