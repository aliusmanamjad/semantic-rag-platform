"""Unit tests for the OpenAI-compatible LLM streaming adapter (B7)."""

from __future__ import annotations

import json

import httpx
import pytest

from app.core.config import Settings
from app.services.llm_provider import LlmConnection, OpenAiCompatibleLlmProvider
from rag.domain.errors import ServiceUnavailableError
from rag.domain.llm import LlmConfig, LlmMessage

pytestmark = pytest.mark.unit

_CONFIG = LlmConfig(model_id="fake-model", temperature=0.1, max_tokens=32)
_MESSAGES = (LlmMessage(role="user", content="hello"),)


def _settings(test_settings: Settings) -> Settings:
    return test_settings.model_copy(update={"llm_max_attempts": 1})


def test_stream_parses_delta_frames_and_stops(test_settings: Settings) -> None:
    body = (
        b'data: {"choices":[{"delta":{"content":"Hel"}}]}\n\n'
        b'data: {"choices":[{"delta":{"content":"lo"}}]}\n\n'
        b"data: [DONE]\n\n"
    )
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, content=body)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        provider = OpenAiCompatibleLlmProvider(
            LlmConnection.from_settings(_settings(test_settings)), client
        )
        tokens = list(provider.stream(_MESSAGES, _CONFIG))

    assert tokens == ["Hel", "lo"]
    assert len(seen) == 1
    assert seen[0].url.path.endswith("/chat/completions")


def test_reasoning_effort_is_sent_only_when_configured(test_settings: Settings) -> None:
    bodies: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(200, content=b"data: [DONE]\n\n")

    base = test_settings.model_copy(update={"llm_max_attempts": 1, "llm_reasoning_effort": None})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        list(
            OpenAiCompatibleLlmProvider(LlmConnection.from_settings(base), client).stream(
                _MESSAGES, _CONFIG
            )
        )
        configured = base.model_copy(update={"llm_reasoning_effort": "none"})
        list(
            OpenAiCompatibleLlmProvider(LlmConnection.from_settings(configured), client).stream(
                _MESSAGES, _CONFIG
            )
        )

    assert "reasoning_effort" not in bodies[0]
    assert bodies[1]["reasoning_effort"] == "none"


def test_non_success_status_is_service_unavailable(test_settings: Settings) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, content=b"{}")

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        provider = OpenAiCompatibleLlmProvider(
            LlmConnection.from_settings(_settings(test_settings)), client
        )
        with pytest.raises(ServiceUnavailableError):
            list(provider.stream(_MESSAGES, _CONFIG))
