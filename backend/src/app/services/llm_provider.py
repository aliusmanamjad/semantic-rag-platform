"""OpenAI-compatible LLM adapter covering Ollama and cloud endpoints."""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import cast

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
        }
        if self._connection.reasoning_effort is not None:
            payload["reasoning_effort"] = self._connection.reasoning_effort
        return payload

    def _tokens(
        self, context: AbstractContextManager[httpx.Response], response: httpx.Response
    ) -> Iterator[str]:
        try:
            for line in response.iter_lines():
                if not line.startswith("data:"):
                    continue
                data = line.removeprefix("data:").strip()
                if data == "[DONE]":
                    break
                delta = _line_delta(data)
                if delta:
                    yield delta
        except httpx.HTTPError as exc:
            raise ServiceUnavailableError("The language model stream failed.") from exc
        finally:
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
    return OpenAiCompatibleLlmProvider(LlmConnection.from_settings(settings), client)


def _line_delta(data: str) -> str:
    try:
        payload = cast(dict[str, object], json.loads(data))
    except json.JSONDecodeError:
        return ""
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        return ""
    delta = choices[0].get("delta")
    if not isinstance(delta, dict):
        return ""
    content = delta.get("content")
    return content if isinstance(content, str) else ""


__all__ = ["LlmConnection", "OpenAiCompatibleLlmProvider", "create_llm_provider"]
