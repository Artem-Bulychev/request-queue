from fastapi.testclient import TestClient

from app.main import app


def test_health_returns_200_when_dependencies_are_available(monkeypatch) -> None:
    monkeypatch.setattr("app.main.check_postgres", lambda: True)
    monkeypatch.setattr("app.main.check_redis", lambda: True)

    response = TestClient(app).get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "checks": {"postgres": "ok", "redis": "ok"},
    }


def test_health_returns_503_when_a_dependency_is_unavailable(monkeypatch) -> None:
    monkeypatch.setattr("app.main.check_postgres", lambda: True)
    monkeypatch.setattr("app.main.check_redis", lambda: False)

    response = TestClient(app).get("/health")

    assert response.status_code == 503
    assert response.json() == {
        "status": "unavailable",
        "checks": {"postgres": "ok", "redis": "unavailable"},
    }


def test_metrics_endpoint_exports_http_metrics() -> None:
    client = TestClient(app)
    client.get("/health")

    response = client.get("/metrics")

    assert response.status_code == 200
    assert "http_requests_total" in response.text
    assert "http_request_duration_seconds" in response.text
