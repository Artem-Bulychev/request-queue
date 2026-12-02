import json
import logging

import pytest

from app.core.config import Settings
from app.services import categorization


@pytest.mark.parametrize(
    ("title", "description", "expected"),
    [
        ("Проблема со счётом", "Не вижу оплату", "billing"),
        ("Не могу войти", "Сброс пароля", "account"),
        ("Ошибка импорта", "Не работает загрузка", "technical"),
        ("Technical import issue", "Cannot upload a file", "technical"),
        ("Вопрос", "Подскажите график работы", "other"),
    ],
)
def test_mock_category_classifies_common_requests(
    title: str, description: str, expected: str
) -> None:
    assert categorization.mock_category(title, description) == expected


def test_llm_category_is_used_when_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        categorization,
        "get_settings",
        lambda: Settings(llm_api_key="test-key"),
    )
    monkeypatch.setattr(categorization, "_check_rate_limit", lambda: True)
    monkeypatch.setattr(
        categorization,
        "_request_llm_category",
        lambda _title, _description: "billing",
    )

    result = categorization.categorize_request("Access issue", "Cannot sign in")

    assert result == "billing"


def test_llm_request_uses_configured_api_and_validates_category(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        categorization,
        "get_settings",
        lambda: Settings(
            llm_api_key="test-key",
            llm_api_url="https://llm.example/v1/chat/completions",
            llm_model="test-model",
        ),
    )

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def read(self) -> bytes:
            return b'{"choices":[{"message":{"content":"technical"}}]}'

    def fake_urlopen(request, *, timeout: float):
        assert request.full_url == "https://llm.example/v1/chat/completions"
        assert request.get_header("Authorization") == "Bearer test-key"
        assert json.loads(request.data)["model"] == "test-model"
        assert timeout == 4
        return FakeResponse()

    monkeypatch.setattr(categorization, "urlopen", fake_urlopen)

    assert categorization._request_llm_category("Ошибка", "Не работает импорт") == "technical"


def test_llm_failure_uses_mock_fallback_and_logs(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr(
        categorization,
        "get_settings",
        lambda: Settings(llm_api_key="test-key"),
    )
    monkeypatch.setattr(categorization, "_check_rate_limit", lambda: True)

    def unavailable(_title: str, _description: str) -> str:
        raise OSError("model unavailable")

    monkeypatch.setattr(categorization, "_request_llm_category", unavailable)

    with caplog.at_level(logging.ERROR, logger="app.services.categorization"):
        result = categorization.categorize_request("Не могу войти", "Проблема с паролем")

    assert result == "account"
    assert "LLM categorization failed" in caplog.text


def test_rate_limit_uses_fallback_without_calling_llm(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        categorization,
        "get_settings",
        lambda: Settings(llm_api_key="test-key"),
    )
    monkeypatch.setattr(categorization, "_check_rate_limit", lambda: False)
    monkeypatch.setattr(
        categorization,
        "_request_llm_category",
        lambda _title, _description: pytest.fail("LLM must not be called over the rate limit"),
    )

    assert categorization.categorize_request("Проблема со счётом", "Оплата") == "billing"
