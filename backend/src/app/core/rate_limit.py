"""Redis-backed fixed-window rate limiting for public and auth routes."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

from redis import Redis
from redis.exceptions import RedisError

from app.core.proxy import resolve_client_host
from rag.domain.errors import RateLimitError, ServiceUnavailableError

_RULE = re.compile(r"^(\d+)/(second|minute|hour)$")
_WINDOW_SECONDS = {"second": 1, "minute": 60, "hour": 3600}
_SCRIPT = """
local current = redis.call('INCR', KEYS[1])
if current == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
return current
"""


@dataclass(frozen=True)
class RateLimitRule:
    limit: int
    window_sec: int


def parse_rate_limit(value: str) -> RateLimitRule:
    """Parse the configured `<count>/<unit>` rate description."""
    match = _RULE.fullmatch(value.strip().lower())
    if match is None:
        raise ValueError(f"Unsupported rate limit: {value}")
    return RateLimitRule(int(match.group(1)), _WINDOW_SECONDS[match.group(2)])


class RateLimiter:
    """Atomic request counting keyed by a hashed client identity."""

    def __init__(self, redis_client: Redis, rule: RateLimitRule, namespace: str) -> None:
        self._redis = redis_client
        self._rule = rule
        self._namespace = namespace

    def check(self, client_ip: str | None) -> None:
        identity = hashlib.sha256((client_ip or "unknown").encode()).hexdigest()
        key = f"ratelimit:{self._namespace}:{identity}"
        try:
            current = self._redis.eval(_SCRIPT, 1, key, self._rule.window_sec)
        except RedisError as exc:
            raise ServiceUnavailableError("Rate limiter unavailable.") from exc
        if int(current) > self._rule.limit:
            raise RateLimitError("Rate limit exceeded.")


def client_ip(
    request_headers: dict[str, str],
    fallback: str = "unknown",
    *,
    trust_forwarded: bool = False,
) -> str:
    """Resolve the limiter identity; forwarded hops are only used behind a trusted proxy."""
    return (
        resolve_client_host(request_headers, fallback, trust_forwarded=trust_forwarded) or fallback
    )
