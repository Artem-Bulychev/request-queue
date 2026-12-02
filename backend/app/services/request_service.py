import logging
import uuid
from typing import Literal

from sqlalchemy.orm import Session

from app.core.errors import InvalidStatusTransition, RequestNotFound
from app.models.request import Request, RequestStatus
from app.repositories.request_repository import RequestRepository
from app.schemas.request import RequestCreate

logger = logging.getLogger(__name__)

ALLOWED_TRANSITIONS: dict[RequestStatus, set[RequestStatus]] = {
    RequestStatus.QUEUED: {RequestStatus.PROCESSING, RequestStatus.FAILED},
    RequestStatus.PROCESSING: {
        RequestStatus.QUEUED,
        RequestStatus.DONE,
        RequestStatus.FAILED,
    },
    RequestStatus.DONE: set(),
    RequestStatus.FAILED: set(),
}


class RequestService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = RequestRepository(db)

    def create(self, data: RequestCreate) -> Request:
        request = Request(
            title=data.title,
            description=data.description,
            status=RequestStatus.QUEUED,
        )
        self.repository.add(request)
        self.db.commit()
        self.db.refresh(request)

        try:
            from app.worker.tasks import process_request

            process_request.delay(str(request.id))
        except Exception as exc:
            logger.exception("Could not enqueue request %s", request.id)
            self.transition(request, RequestStatus.FAILED, error_message=str(exc))
        return request

    def get(self, request_id: uuid.UUID) -> Request:
        request = self.repository.get(request_id)
        if request is None:
            raise RequestNotFound(str(request_id))
        return request

    def list(
        self,
        *,
        status: RequestStatus | None,
        limit: int,
        offset: int,
        created_order: Literal["asc", "desc"] = "desc",
    ) -> tuple[list[Request], int]:
        return self.repository.list(
            status=status,
            limit=limit,
            offset=offset,
            created_order=created_order,
        )

    def transition(
        self,
        request: Request,
        target: RequestStatus,
        *,
        error_message: str | None = None,
    ) -> Request:
        if target not in ALLOWED_TRANSITIONS[request.status]:
            raise InvalidStatusTransition(request.status.value, target.value)
        request.status = target
        request.error_message = error_message
        self.db.commit()
        self.db.refresh(request)
        return request
