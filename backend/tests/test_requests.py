import uuid

import pytest
from sqlalchemy.orm import Session

from app.core.errors import InvalidStatusTransition
from app.models.request import Request, RequestStatus
from app.repositories.request_repository import RequestRepository
from app.services.request_service import RequestService
from app.worker import tasks


def fail_processing(_: float) -> None:
    raise RuntimeError("boom")


def test_invalid_status_transition_returns_conflict(db_session: Session) -> None:
    request = Request(title="Help", description="Need help", status=RequestStatus.QUEUED)
    db_session.add(request)
    db_session.commit()

    with pytest.raises(InvalidStatusTransition):
        RequestService(db_session).transition(request, RequestStatus.DONE)


def test_worker_marks_request_failed_after_final_error(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    request = Request(title="Help", description="Need help", status=RequestStatus.QUEUED)
    db_session.add(request)
    db_session.commit()
    request_id = str(request.id)

    monkeypatch.setattr(tasks, "SessionLocal", lambda: db_session)
    monkeypatch.setattr(tasks.time, "sleep", fail_processing)

    tasks.process_request.push_request(retries=tasks.process_request.max_retries)
    try:
        tasks.process_request.run(request_id)
    finally:
        tasks.process_request.pop_request()

    saved_request = db_session.get(Request, uuid.UUID(request_id))
    assert saved_request is not None
    assert saved_request.status == RequestStatus.FAILED
    assert saved_request.error_message == "boom"


def test_repository_only_reclaims_processing_request_on_redelivery(db_session: Session) -> None:
    request = Request(title="Help", description="Need help", status=RequestStatus.PROCESSING)
    db_session.add(request)
    db_session.commit()

    repository = RequestRepository(db_session)
    assert repository.claim(request.id) is None
    reclaimed = repository.claim(request.id, redelivered=True)
    assert reclaimed is not None
    assert reclaimed.status == RequestStatus.PROCESSING


def test_request_api_create_filter_and_get(
    client, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(tasks.process_request, "delay", lambda _: None)

    created = client.post(
        "/api/requests",
        json={"title": "Access issue", "description": "Cannot sign in"},
    )
    assert created.status_code == 201
    request_data = created.json()
    assert request_data["status"] == "queued"

    listed = client.get("/api/requests", params={"status": "queued", "limit": 1})
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["id"] == request_data["id"]

    fetched = client.get(f"/api/requests/{request_data['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == request_data["id"]

    missing = client.get(f"/api/requests/{uuid.uuid4()}")
    assert missing.status_code == 404


def test_request_api_rejects_blank_title(client) -> None:
    response = client.post(
        "/api/requests",
        json={"title": "  ", "description": "Cannot sign in"},
    )
    assert response.status_code == 422
