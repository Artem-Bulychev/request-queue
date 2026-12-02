import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.request import RequestStatus
from app.schemas.request import RequestCreate, RequestList, RequestRead
from app.services.request_service import RequestService

router = APIRouter(prefix="/api/requests", tags=["requests"])
DbSession = Annotated[Session, Depends(get_db)]


@router.post("", response_model=RequestRead, status_code=status.HTTP_201_CREATED)
def create_request(payload: RequestCreate, db: DbSession) -> RequestRead:
    return RequestService(db).create(payload)


@router.get("", response_model=RequestList)
def list_requests(
    db: DbSession,
    request_status: Annotated[RequestStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> RequestList:
    items, total = RequestService(db).list(status=request_status, limit=limit, offset=offset)
    return RequestList(items=items, total=total, limit=limit, offset=offset)


@router.get("/{request_id}", response_model=RequestRead)
def get_request(request_id: uuid.UUID, db: DbSession) -> RequestRead:
    return RequestService(db).get(request_id)
