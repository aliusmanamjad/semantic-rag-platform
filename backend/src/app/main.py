from __future__ import annotations

import logging
import uuid
from collections.abc import AsyncIterator

import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from redis import Redis
from starlette.responses import Response

from app.api.ops import router as ops_router
from app.api.v1.router import router as v1_router
from app.core.config import Settings, get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import bind_request_id, configure_logging, reset_request_id
from app.db.session import create_db_engine, create_session_factory
from app.services.embedding_provider import create_embedding_provider
from app.services.inline_processing import InlineProcessingQueue, StepRunner
from app.services.llm_provider import create_llm_provider
from app.services.public_chat import PublicChatStore
from app.workers.queue import CeleryProcessingQueue
from rag.ports import EmbeddingProvider, LlmProvider, ProcessingQueue

logger = logging.getLogger(__name__)


def create_app(
    settings: Settings | None = None,
    *,
    processing_queue: ProcessingQueue | None = None,
    embedding_provider: EmbeddingProvider | None = None,
    llm_provider: LlmProvider | None = None,
) -> FastAPI:
    """Build the application; all mutable resources are created by the lifespan."""
    resolved = settings or get_settings()
    configure_logging(resolved)
    if resolved.trust_proxy_headers and not resolved.trusted_proxy_networks:
        logger.warning(
            "TRUST_PROXY_HEADERS is enabled but TRUSTED_PROXY_IPS is empty; "
            "forwarded headers will be ignored.",
            extra={"trust_proxy_headers": True},
        )
    app = FastAPI(
        title="Semantic RAG Platform API",
        version="0.1.0",
        docs_url="/docs" if resolved.app_env == "development" else None,
        lifespan=lifespan,
    )
    app.state.settings = resolved
    app.state.processing_queue = processing_queue or _default_queue(resolved)
    app.state.embedding_provider = embedding_provider or create_embedding_provider(resolved)
    app.state.llm_provider = llm_provider
    app.state.public_chat_store = PublicChatStore(resolved.chat_history_turns)

    if resolved.cors_origin_list:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(resolved.cors_origin_list),
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    @app.middleware("http")
    async def security_headers(request: Request, call_next: object) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault(
            "Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'"
        )
        if resolved.app_env == "production":
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response

    @app.middleware("http")
    async def request_context(request: Request, call_next: object) -> Response:
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        token = bind_request_id(request_id)
        try:
            response = await call_next(request)
        finally:
            reset_request_id(token)
        response.headers["X-Request-ID"] = request_id
        return response

    register_exception_handlers(app)
    app.include_router(ops_router)
    app.include_router(v1_router)
    return app


async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Create and dispose process-scoped clients for one application run."""
    settings: Settings = app.state.settings
    engine = create_db_engine(settings)
    redis_client = Redis.from_url(settings.redis_url, decode_responses=False)
    http_client = httpx.Client(timeout=settings.llm_timeout_sec)

    app.state.engine = engine
    app.state.session_factory = create_session_factory(engine)
    app.state.redis = redis_client
    app.state.http_client = http_client
    if app.state.llm_provider is None:
        app.state.llm_provider = create_llm_provider(settings, http_client)

    try:
        yield
    finally:
        queue = app.state.processing_queue
        if isinstance(queue, InlineProcessingQueue):
            queue.shutdown()
        http_client.close()
        redis_client.close()
        engine.dispose()


def _default_queue(settings: Settings) -> ProcessingQueue:
    """Choose the queue implementation from PROCESSING_MODE."""
    if settings.processing_mode != "inline":
        return CeleryProcessingQueue(settings)
    holder: dict[str, InlineProcessingQueue] = {}

    def build_service() -> StepRunner:
        from app.workers.providers import create_processing_service

        return create_processing_service(settings, queue=holder["queue"])

    inline = InlineProcessingQueue(build_service)
    holder["queue"] = inline
    return inline


app = create_app()
