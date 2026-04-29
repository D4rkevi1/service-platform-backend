import json
import logging

from app.core.logging_config import JsonFormatter
from app.core.middleware import RateLimitMiddleware
from app.core.settings import settings


def test_json_formatter_outputs_structured_log():
    formatter = JsonFormatter()
    record = logging.LogRecord(
        name="test_logger",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="hello",
        args=(),
        exc_info=None,
    )

    payload = json.loads(formatter.format(record))

    assert payload["level"] == "INFO"
    assert payload["logger"] == "test_logger"
    assert payload["message"] == "hello"
    assert payload["timestamp"]


def test_rate_limit_memory_blocks_after_limit(monkeypatch):
    monkeypatch.setattr(settings, "RATE_LIMIT_BACKEND", "memory")
    middleware = RateLimitMiddleware(app=lambda scope, receive, send: None)

    assert middleware._is_request_allowed_in_memory("key", 1, 60) is True
    assert middleware._is_request_allowed_in_memory("key", 1, 60) is False


def test_rate_limit_redis_disabled_without_url(monkeypatch):
    monkeypatch.setattr(settings, "RATE_LIMIT_BACKEND", "redis")
    monkeypatch.setattr(settings, "REDIS_URL", None)

    middleware = RateLimitMiddleware(app=lambda scope, receive, send: None)

    assert middleware.redis_client is None


def test_rate_limit_redis_fallback_to_memory(monkeypatch):
    monkeypatch.setattr(settings, "RATE_LIMIT_BACKEND", "memory")
    middleware = RateLimitMiddleware(app=lambda scope, receive, send: None)

    class BrokenRedis:
        def incr(self, key):
            raise RuntimeError("redis unavailable")

    middleware.redis_client = BrokenRedis()

    allowed = middleware._is_request_allowed_in_redis("fallback-key", 1, 60)

    assert allowed is True
    assert middleware.redis_client is None
    assert middleware._is_request_allowed_in_memory("fallback-key", 1, 60) is False
