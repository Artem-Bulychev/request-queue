import asyncio
import uuid
from datetime import UTC, datetime

import pytest
from celery.exceptions import Retry
from fastapi import Request as HttpRequest
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import InvalidStatusTransition
from app.main import invalid_transition_handler
from app.models.request import Request, RequestStatus
from app.repositories.request_repository import RequestRepository
from app.services.request_service import RequestService
from app.worker import tasks


def fail_processing(_: float) -> None:
    raise RuntimeError("boom")


def run_worker_task(request_id: str, *, retries: int = 0, redelivered: bool = False) -> None:
    tasks.process_request.push_request(
        retries=retries,
        delivery_info={"redelivered": redelivered},
    )
    try:
        tasks.process_request.run(request_id)
    finally:
        tasks.process_request.pop_request()


def test_invalid_status_transition_returns_conflict(db_session: Session) -> None:
    request = Request(title="Help", description="Need help", status=RequestStatus.QUEUED)
    db_session.add(request)
    db_session.commit()

    with pytest.raises(InvalidStatusTransition):
        RequestService(db_session).transition(request, RequestStatus.DONE)

    response = asyncio.run(
        invalid_transition_handler(
            HttpRequest(
                {
                    "type": "http",
                    "asgi": {"version": "3.0"},
                    "http_version": "1.1",
                    "method": "POST",
                    "scheme": "http",
                    "path": "/api/requests/example/status",
                    "raw_path": b"/api/requests/example/status",
                    "query_string": b"",
                    "headers": [],
                    "server": ("testserver", 80),
                    "client": ("testclient", 50000),
                    "root_path": "",
                }
            ),
            InvalidStatusTransition("queued", "done"),
        )
    )
    assert response.status_code == 409


@pytest.mark.parametrize(
    ("initial_status", "target_status"),
    [
        (RequestStatus.QUEUED, RequestStatus.PROCESSING),
        (RequestStatus.PROCESSING, RequestStatus.DONE),
        (RequestStatus.PROCESSING, RequestStatus.FAILED),
    ],
)
def test_valid_status_transitions_are_persisted(
    db_session: Session,
    initial_status: RequestStatus,
    target_status: RequestStatus,
) -> None:
    request = Request(title="Help", description="Need help", status=initial_status)
    db_session.add(request)
    db_session.commit()
    request_id = request.id

    updated = RequestService(db_session).transition(
        request,
        target_status,
        error_message="worker error" if target_status == RequestStatus.FAILED else None,
    )

    persisted = db_session.get(Request, request_id)
    assert updated.status == target_status
    assert persisted is not None
    assert persisted.status == target_status
    assert persisted.error_message == (
        "worker error" if target_status == RequestStatus.FAILED else None
    )


def test_database_url_escapes_password_from_environment() -> None:
    settings = Settings(
        postgres_user="queue-user",
        postgres_password="p@ss:/word",
        postgres_host="db",
    )

    assert settings.sqlalchemy_database_url == (
        "postgresql+psycopg://queue-user:p%40ss%3A%2Fword@db:5432/request_queue"
    )


def test_worker_marks_request_failed_after_final_error(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    request = Request(title="Help", description="Need help", status=RequestStatus.QUEUED)
    db_session.add(request)
    db_session.commit()
    request_id = str(request.id)

    monkeypatch.setattr(tasks, "SessionLocal", lambda: db_session)
    monkeypatch.setattr(tasks.time, "sleep", fail_processing)

    run_worker_task(request_id, retries=tasks.process_request.max_retries)

    saved_request = db_session.get(Request, uuid.UUID(request_id))
    assert saved_request is not None
    assert saved_request.status == RequestStatus.FAILED
    assert saved_request.error_message == "boom"


def test_worker_processes_queued_request_and_skips_duplicate(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    request = Request(title="Help", description="Need help", status=RequestStatus.QUEUED)
    db_session.add(request)
    db_session.commit()
    request_id = str(request.id)
    processing_calls = 0

    def fake_processing(_: float) -> None:
        nonlocal processing_calls
        processing_calls += 1

    monkeypatch.setattr(tasks, "SessionLocal", lambda: db_session)
    monkeypatch.setattr(tasks.time, "sleep", fake_processing)
    monkeypatch.setattr(tasks.categorize_request_task, "delay", lambda _: None)

    run_worker_task(request_id)
    run_worker_task(request_id)

    saved_request = db_session.get(Request, request.id)
    assert saved_request is not None
    assert saved_request.status == RequestStatus.DONE
    assert processing_calls == 1


def test_categorization_task_persists_category_and_skips_repeat(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    request = Request(title="Need help", description="Cannot sign in", status=RequestStatus.DONE)
    db_session.add(request)
    db_session.commit()
    request_id = str(request.id)
    monkeypatch.setattr(tasks, "SessionLocal", lambda: db_session)
    monkeypatch.setattr(
        tasks,
        "categorize_request",
        lambda _title, _description: "account",
    )

    tasks.categorize_request_task.run(request_id)
    tasks.categorize_request_task.run(request_id)

    saved_request = db_session.get(Request, request.id)
    assert saved_request is not None
    assert saved_request.category == "account"


def test_worker_retries_processing_error_then_marks_failed(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    request = Request(title="Help", description="Need help", status=RequestStatus.QUEUED)
    db_session.add(request)
    db_session.commit()
    request_id = str(request.id)
    retry_delays: list[int] = []
    monkeypatch.setattr(tasks, "SessionLocal", lambda: db_session)
    monkeypatch.setattr(tasks.time, "sleep", fail_processing)

    process_attempts = 0

    def fail_counted(_: float) -> None:
        nonlocal process_attempts
        process_attempts += 1
        raise RuntimeError("boom")

    monkeypatch.setattr(tasks.time, "sleep", fail_counted)

    def record_retry(*, exc: Exception, countdown: int) -> None:
        retry_delays.append(countdown)
        raise Retry(exc=exc)

    monkeypatch.setattr(tasks.process_request, "retry", record_retry)

    for attempt, expected_delay in enumerate((1, 2, 4)):
        with pytest.raises(Retry):
            run_worker_task(request_id, retries=attempt)

        saved_request = db_session.get(Request, request.id)
        assert saved_request is not None
        assert saved_request.status == RequestStatus.QUEUED
        assert saved_request.error_message == "boom"
        assert retry_delays == [1, 2, 4][: attempt + 1]
        assert retry_delays[-1] == expected_delay
        assert process_attempts == attempt + 1

    run_worker_task(request_id, retries=tasks.process_request.max_retries)
    saved_request = db_session.get(Request, request.id)
    assert saved_request is not None
    assert saved_request.status == RequestStatus.FAILED
    assert saved_request.error_message == "boom"
    assert retry_delays == [1, 2, 4]
    assert process_attempts == tasks.process_request.max_retries + 1

    run_worker_task(request_id)
    assert retry_delays == [1, 2, 4]
    assert process_attempts == tasks.process_request.max_retries + 1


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
    assert fetched.json()["title"] == "Access issue"
    assert fetched.json()["description"] == "Cannot sign in"
    assert fetched.json()["status"] == "queued"

    missing = client.get(f"/api/requests/{uuid.uuid4()}")
    assert missing.status_code == 404


def test_request_api_filter_and_paginate_results(
    client, db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(tasks.process_request, "delay", lambda _: None)
    request_ids: list[str] = []
    for index in range(3):
        response = client.post(
            "/api/requests",
            json={"title": f"Request {index}", "description": f"Description {index}"},
        )
        assert response.status_code == 201
        request_ids.append(response.json()["id"])

    first_request = db_session.get(Request, uuid.UUID(request_ids[0]))
    assert first_request is not None
    RequestService(db_session).transition(first_request, RequestStatus.PROCESSING)
    RequestService(db_session).transition(first_request, RequestStatus.DONE)

    all_requests = client.get("/api/requests", params={"limit": 2, "offset": 0})
    assert all_requests.status_code == 200
    first_page = all_requests.json()
    assert first_page["total"] == 3
    assert len(first_page["items"]) == 2
    assert first_page["limit"] == 2
    assert first_page["offset"] == 0

    second_page_response = client.get("/api/requests", params={"limit": 2, "offset": 2})
    assert second_page_response.status_code == 200
    second_page = second_page_response.json()
    assert second_page["total"] == 3
    assert len(second_page["items"]) == 1
    assert second_page["offset"] == 2
    assert {item["id"] for item in first_page["items"] + second_page["items"]} == set(
        request_ids
    )

    done_requests = client.get("/api/requests", params={"status": "done"})
    assert done_requests.status_code == 200
    assert done_requests.json()["total"] == 1
    assert done_requests.json()["items"][0]["id"] == request_ids[0]


def test_request_api_sorts_by_creation_date_in_both_directions(
    client, db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(tasks.process_request, "delay", lambda _: None)
    dates = [
        datetime(2026, 12, day, tzinfo=UTC)
        for day in (1, 2, 3)
    ]
    requests = [
        Request(title=f"Request {day}", description="Sort test", created_at=created_at)
        for day, created_at in enumerate(dates, start=1)
    ]
    db_session.add_all(requests)
    db_session.commit()
    expected_ids = [str(request.id) for request in requests]

    newest_first = client.get("/api/requests", params={"created_order": "desc"})
    oldest_first = client.get("/api/requests", params={"created_order": "asc"})
    invalid_order = client.get("/api/requests", params={"created_order": "random"})

    assert newest_first.status_code == 200
    assert [item["id"] for item in newest_first.json()["items"]] == expected_ids[::-1]
    assert oldest_first.status_code == 200
    assert [item["id"] for item in oldest_first.json()["items"]] == expected_ids
    assert invalid_order.status_code == 422


def test_request_api_rejects_blank_title(client) -> None:
    response = client.post(
        "/api/requests",
        json={"title": "  ", "description": "Cannot sign in"},
    )
    assert response.status_code == 422


def test_request_api_rejects_invalid_status_and_pagination(client) -> None:
    invalid_status = client.get("/api/requests", params={"status": "unknown"})
    invalid_limit = client.get("/api/requests", params={"limit": 0})
    invalid_offset = client.get("/api/requests", params={"offset": -1})

    assert invalid_status.status_code == 422
    assert invalid_limit.status_code == 422
    assert invalid_offset.status_code == 422
