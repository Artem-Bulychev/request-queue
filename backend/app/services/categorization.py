import json
import logging
import time
from urllib.error import URLError
from urllib.request import Request, urlopen

from redis import Redis

from app.core.config import get_settings

logger = logging.getLogger(__name__)

CATEGORIES = {"account", "billing", "technical", "other"}
RATE_LIMIT_SCRIPT = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end
return count
"""


def mock_category(title: str, description: str) -> str:
    text = f"{title} {description}".casefold()
    if any(word in text for word in ("оплат", "счёт", "счет", "платеж", "billing", "invoice")):
        return "billing"
    if any(word in text for word in ("войти", "аккаунт", "парол", "login", "account")):
        return "account"
    if any(
        word in text
        for word in (
            "ошибк",
            "не работает",
            "сбой",
            "импорт",
            "error",
            "bug",
            "technical",
            "import",
            "upload",
            "issue",
            "failure",
            "not working",
        )
    ):
        return "technical"
    return "other"


def _check_rate_limit() -> bool:
    settings = get_settings()
    minute = int(time.time() // 60)
    key = f"request-queue:llm-rate:{minute}"
    with Redis.from_url(
        settings.redis_url,
        socket_connect_timeout=1,
        socket_timeout=1,
    ) as client:
        count = int(client.eval(RATE_LIMIT_SCRIPT, 1, key, 65))
    return count <= settings.llm_requests_per_minute


def _request_llm_category(title: str, description: str) -> str:
    settings = get_settings()
    request = Request(
        settings.llm_api_url,
        data=json.dumps(
            {
                "model": settings.llm_model,
                "temperature": 0,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "Classify the support request. Reply with exactly one lowercase "
                            "category: account, billing, technical, or other."
                        ),
                    },
                    {
                        "role": "user",
                        "content": f"Title: {title[:200]}\nDescription: {description[:2000]}",
                    },
                ],
            }
        ).encode(),
        headers={
            "Authorization": f"Bearer {settings.llm_api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urlopen(request, timeout=4) as response:
        payload = json.loads(response.read())

    category = payload["choices"][0]["message"]["content"].strip().casefold()
    if category not in CATEGORIES:
        raise ValueError("LLM returned an unsupported category")
    return category


def categorize_request(title: str, description: str) -> str:
    settings = get_settings()
    fallback = mock_category(title, description)
    if not settings.llm_api_key:
        return fallback

    try:
        if not _check_rate_limit():
            logger.warning("LLM categorization rate limit reached; using mock category")
            return fallback
        return _request_llm_category(title, description)
    except (OSError, URLError, TimeoutError, ValueError, KeyError, IndexError, TypeError):
        logger.exception("LLM categorization failed; using mock category")
        return fallback
    except Exception:
        logger.exception("LLM categorization unavailable; using mock category")
        return fallback
