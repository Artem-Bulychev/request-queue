import uuid
from typing import Literal

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models.request import Request, RequestStatus


class RequestRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, request: Request) -> Request:
        self.db.add(request)
        self.db.flush()
        return request

    def get(self, request_id: uuid.UUID) -> Request | None:
        return self.db.get(Request, request_id)

    def list(
        self,
        *,
        status: RequestStatus | None,
        limit: int,
        offset: int,
        created_order: Literal["asc", "desc"] = "desc",
    ) -> tuple[list[Request], int]:
        statement = select(Request)
        count_statement = select(func.count()).select_from(Request)
        if status is not None:
            statement = statement.where(Request.status == status)
            count_statement = count_statement.where(Request.status == status)

        created_at_order = (
            Request.created_at.asc() if created_order == "asc" else Request.created_at.desc()
        )
        items = list(
            self.db.scalars(
                statement.order_by(created_at_order, Request.id.desc())
                .limit(limit)
                .offset(offset)
            )
        )
        total = self.db.scalar(count_statement) or 0
        return items, total

    def claim(self, request_id: uuid.UUID, *, redelivered: bool = False) -> Request | None:
        claimable_statuses = [RequestStatus.QUEUED]
        if redelivered:
            claimable_statuses.append(RequestStatus.PROCESSING)
        result = self.db.execute(
            update(Request)
            .where(Request.id == request_id, Request.status.in_(claimable_statuses))
            .values(status=RequestStatus.PROCESSING, error_message=None, updated_at=func.now())
        )
        if result.rowcount != 1:
            return None
        self.db.commit()
        return self.get(request_id)

    def set_category(self, request_id: uuid.UUID, category: str) -> bool:
        result = self.db.execute(
            update(Request)
            .where(
                Request.id == request_id,
                Request.status == RequestStatus.DONE,
                Request.category.is_(None),
            )
            .values(category=category, updated_at=func.now())
        )
        self.db.commit()
        return result.rowcount == 1
