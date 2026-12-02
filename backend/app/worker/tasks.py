import logging
import random
import time
import uuid

from app.core.database import SessionLocal
from app.models.request import RequestStatus
from app.repositories.request_repository import RequestRepository
from app.services.request_service import RequestService
from app.worker.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=3, name="requests.process")
def process_request(self, request_id: str) -> None:
    parsed_id = uuid.UUID(request_id)
    with SessionLocal() as db:
        repository = RequestRepository(db)
        redelivered = bool((self.request.delivery_info or {}).get("redelivered"))
        request = repository.claim(parsed_id, redelivered=redelivered)
        if request is None:
            logger.info("Skipping duplicate or stale task for request %s", parsed_id)
            return

        try:
            time.sleep(random.uniform(2, 5))
        except Exception as exc:
            service = RequestService(db)
            if self.request.retries >= self.max_retries:
                service.transition(request, RequestStatus.FAILED, error_message=str(exc))
                logger.exception("Request %s failed after retries", parsed_id)
                return

            service.transition(request, RequestStatus.QUEUED, error_message=str(exc))
            logger.exception("Request %s processing failed; scheduling retry", parsed_id)
            raise self.retry(exc=exc, countdown=2**self.request.retries) from exc

        RequestService(db).transition(request, RequestStatus.DONE)
        logger.info("Request %s processed successfully", parsed_id)
