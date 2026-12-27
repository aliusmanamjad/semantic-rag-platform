"""OpenAI-compatible LLM adapter covering Ollama and cloud endpoints."""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass, field

import httpx
from tenacity import (
    Retrying,
    before_sleep_log,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
)

from app.core.config import Settings
from rag.domain.errors import ServiceUnavailableError, ValidationError
from rag.domain.llm import LlmConfig, LlmMessage
from rag.ports import LlmProvider

logger = logging.getLogger(__name__)

_PROVIDER = "openai_compatible"


@dataclass(frozen=True, slots=True)
class LlmConnection:
    """Reachability and request shape for one OpenAI-compatible endpoint."""

    base_url: str
    model_id: str = ""
    api_key: str = ""
    timeout_sec: float = 60.0
    max_attempts: int = 3
    reasoning_effort: str | None = None


@dataclass(slots=True)
class LlmUsage:
    """Token usage reported by the provider when available."""

    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None
    raw: dict[str, object] = field(default_factory=dict)

    @classmethod
    def from_settings(cls, settings: Settings) -> LlmConnection:
        return cls(
            base_url=settings.llm_base_url,
            model_id=settings.llm_model,
            api_key=settings.llm_api_key,
            timeout_sec=settings.llm_timeout_sec,
            max_attempts=settings.llm_max_attempts,
            reasoning_effort=settings.llm_reasoning_effort,
        )


class OpenAiCompatibleLlmProvider:
    """Stream chat completions; connection failures retry before any token is emitted."""

    def __init__(self, connection: LlmConnection, client: httpx.Client) -> None:
        self._connection = connection
        self._client = client
        self._url = f"{connection.base_url.rstrip('/')}/chat/completions"
        self.last_usage: LlmUsage | None = None
        self._retryer = Retrying(
            stop=stop_after_attempt(connection.max_attempts),
            wait=wait_exponential_jitter(multiplier=0.5, max=4),
            retry=retry_if_exception_type(ServiceUnavailableError),
            before_sleep=before_sleep_log(logger, logging.WARNING),
            reraise=True,
        )

    @property
    def model_id(self) -> str:
        return self._connection.model_id

    def stream(self, messages: Sequence[LlmMessage], config: LlmConfig) -> Iterator[str]:
        """Open the stream with bounded retries, then return its token iterator."""
        return self._retryer(self._open_stream, messages, config)

    def _open_stream(self, messages: Sequence[LlmMessage], config: LlmConfig) -> Iterator[str]:
        headers = self._headers()
        payload = self._payload(messages, config)
        try:
            context: AbstractContextManager[httpx.Response] = self._client.stream(
                "POST",
                self._url,
                json=payload,
                headers=headers,
                timeout=self._connection.timeout_sec,
            )
            response = context.__enter__()
        except httpx.HTTPError as exc:
            raise ServiceUnavailableError("The language model is unavailable.") from exc
        if response.status_code >= 400:
            self._close(context, response)
            logger.warning("LLM request failed", extra={"status": response.status_code})
            raise ServiceUnavailableError("The language model is unavailable.")
        return self._tokens(context, response)

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self._connection.api_key:
            headers["Authorization"] = f"Bearer {self._connection.api_key}"
        return headers

    def _payload(self, messages: Sequence[LlmMessage], config: LlmConfig) -> dict[str, object]:
        payload: dict[str, object] = {
            "model": config.model_id,
            "messages": [{"role": item.role, "content": item.content} for item in messages],
            "temperature": config.temperature,
            "max_tokens": config.max_tokens,
            "stream": True,
            # Request usage in the final stream chunk when supported (OpenAI-compatible).
            "stream_options": {"include_usage": True},
        }
        if self._connection.reasoning_effort is not None:
            payload["reasoning_effort"] = self._connection.reasoning_effort
        return payload

    def _tokens(
        self, context: AbstractContextManager[httpx.Response], response: httpx.Response
    ) -> Iterator[str]:
        usage = LlmUsage()
        try:
            for line in response.iter_lines():
                if not line.startswith("data:"):
                    continue
                data = line.removeprefix("data:").strip()
                if data == "[DONE]":
                    break
                payload = _load_json(data)
                _capture_usage(usage, payload)
                delta = _line_delta(payload)
                if delta:
                    yield delta
        except httpx.HTTPError as exc:
            raise ServiceUnavailableError("The language model stream failed.") from exc
        finally:
            self.last_usage = usage
            self._close(context, response)

    def _close(
        self, context: AbstractContextManager[httpx.Response], response: httpx.Response
    ) -> None:
        _ = response
        try:
            context.__exit__(None, None, None)
        except httpx.HTTPError:
            logger.warning("LLM stream close failed")


def create_llm_provider(settings: Settings, client: httpx.Client) -> LlmProvider:
    """Select the configured LLM adapter; unsupported providers fail fast."""
    if settings.llm_provider != _PROVIDER:
        raise ValidationError("The configured LLM provider is not supported.")
    connection = LlmConnection(
        base_url=settings.llm_base_url,
        model_id=settings.llm_model,
        api_key=settings.llm_api_key,
        timeout_sec=settings.llm_timeout_sec,
        max_attempts=settings.llm_max_attempts,
        reasoning_effort=settings.llm_reasoning_effort,
    )
    return OpenAiCompatibleLlmProvider(connection, client)


def _load_json(data: str) -> dict[str, object] | None:
    try:
        payload = json.loads(data)
    except json.JSONDecodeError:
        return None
    return payload if isinstance(payload, dict) else None


def _line_delta(payload: dict[str, object] | None) -> str:
    if payload is None:
        return ""
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        return ""
    delta = choices[0].get("delta")
    if not isinstance(delta, dict):
        return ""
    content = delta.get("content")
    return content if isinstance(content, str) else ""


def _capture_usage(usage: LlmUsage, payload: dict[str, object] | None) -> None:
    if payload is None:
        return
    raw = payload.get("usage")
    if not isinstance(raw, dict):
        return
    usage.raw = {str(k): v for k, v in raw.items()}
    for name in ("prompt_tokens", "completion_tokens", "total_tokens"):
        value = raw.get(name)
        if isinstance(value, int):
            setattr(usage, name, value)


__all__ = ["LlmConnection", "LlmUsage", "OpenAiCompatibleLlmProvider", "create_llm_provider"]
