from __future__ import annotations

from typing import Annotated

import httpx
from fastapi import Depends, Request
from redis import Redis
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.proxy import (
    origin_matches,
    peer_is_trusted,
    resolve_request_host,
    resolve_request_scheme,
)
from app.core.rate_limit import RateLimiter, client_ip, parse_rate_limit
from app.core.security import PasswordManager, TokenManager
from app.db.enums import STAFF_ROLES
from app.db.models.auth import User
from app.db.session import get_session
from app.services.access import AccessContext
from app.services.admin import AdminService
from app.services.api_clients import ApiClientService
from app.services.auth import AuthService
from app.services.catalog import KnowledgeBaseService
from app.services.chat import ChatService
from app.services.chat_review import ChatReviewService
from app.services.conversations import ConversationService
from app.services.document_actions import DocumentLifecycleService
from app.services.document_attention import DocumentAttentionService
from app.services.duplicates import DuplicateService
from app.services.faq_cache import FaqService, SemanticCache
from app.services.feedback import FeedbackService
from app.services.llm_registry import LlmRegistryService, LlmResolver
from app.services.ops import ReadinessService
from app.services.public_chat import PublicChatStore
from app.services.public_sessions import PublicSessionService
from app.services.reranker_provider import CrossEncoderReranker
from app.services.retrieval import RetrievalService
from app.services.uat import UatService
from app.services.web_captures import WebCaptureService
from app.services.web_ingest import WebCorpusIngestor
from rag.domain.errors import ForbiddenError, UnauthorizedError
from rag.ports import (
    EmbeddingProvider,
    FileStore,
    LlmProvider,
    LocalFileStore,
    ProcessingQueue,
    Reranker,
)
from rag.services import create_answer_service
from rag.services.answer import AnswerService as RagAnswerService

_UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
_COOKIE_AUTH = ("access", "refresh", "pubsid")
SessionDep = Annotated[Session, Depends(get_session)]


def settings_dependency(request: Request) -> Settings:
    return request.app.state.settings


def session_factory_dependency(request: Request) -> sessionmaker[Session]:
    return request.app.state.session_factory


def redis_dependency(request: Request) -> Redis:
    return request.app.state.redis


def http_client_dependency(request: Request) -> httpx.Client:
    return request.app.state.http_client


def embedding_provider_dependency(request: Request) -> EmbeddingProvider:
    return request.app.state.embedding_provider


def retrieval_service_dependency(
    request: Request,
    factory: Annotated[sessionmaker[Session], Depends(session_factory_dependency)],
    provider: Annotated[EmbeddingProvider, Depends(embedding_provider_dependency)],
    reranker: Annotated[Reranker | None, Depends(reranker_service_dependency)],
) -> RetrievalService:
    return RetrievalService(request.app.state.settings, factory, provider, reranker=reranker)


def reranker_service_dependency(request: Request) -> Reranker | None:
    settings: Settings = request.app.state.settings
    if not settings.rerank_enabled:
        return None
    return CrossEncoderReranker(
        settings.rerank_model, settings.embedding_device, settings.rerank_min_score
    )


def readiness_service_dependency(request: Request) -> ReadinessService:
    return ReadinessService(
        settings=request.app.state.settings,
        session_factory=request.app.state.session_factory,
        redis_client=request.app.state.redis,
        http_client=request.app.state.http_client,
    )


def password_manager_dependency(request: Request) -> PasswordManager:
    return PasswordManager(request.app.state.settings)


def token_manager_dependency(request: Request) -> TokenManager:
    return TokenManager(request.app.state.settings)


def auth_service_dependency(
    request: Request,
    session: SessionDep,
    passwords: Annotated[PasswordManager, Depends(password_manager_dependency)],
    tokens: Annotated[TokenManager, Depends(token_manager_dependency)],
) -> AuthService:
    return AuthService(request.app.state.settings, session, passwords, tokens)


def auth_rate_limiter_dependency(
    request: Request,
    redis_client: Annotated[Redis, Depends(redis_dependency)],
) -> RateLimiter:
    settings: Settings = request.app.state.settings
    return RateLimiter(redis_client, parse_rate_limit(settings.auth_rate_limit), "auth")


def _trusted_peer(request: Request, settings: Settings) -> bool:
    """Trust forwarded headers only from an explicitly allow-listed direct peer."""
    if not settings.trust_proxy_headers:
        return False
    peer = request.client.host if request.client else None
    return peer_is_trusted(peer, settings.trusted_proxy_networks)


def request_client_ip(request: Request, settings: Settings) -> str | None:
    """Return the rate-limit identity, honouring forwarded hops only when trusted."""
    peer = request.client.host if request.client else None
    return client_ip(dict(request.headers), peer, trust_forwarded=_trusted_peer(request, settings))


def assert_same_origin(
    request: Request,
    settings: Annotated[Settings, Depends(settings_dependency)],
) -> None:
    """Reject unsafe requests that are cross-origin or cookie-authenticated without Origin.

    A trusted same-origin reverse proxy changes `Host` to the backend but keeps
    the browser `Origin`; Next.js forwards the original host in `x-forwarded-host`
    and the scheme in `x-forwarded-proto`. Those headers are honoured only when
    the direct peer is in `TRUSTED_PROXY_IPS`, never by default.

    API-key clients are not cookie-authenticated, so they may omit `Origin`;
    they are still rejected whenever an `Origin` is present and does not match.
    """
    if request.method not in _UNSAFE_METHODS:
        return
    trusted = _trusted_peer(request, settings)
    headers = dict(request.headers)
    scheme = resolve_request_scheme(headers, request.url.scheme, trust_forwarded=trusted)
    host = resolve_request_host(headers, trust_forwarded=trusted)
    origin = request.headers.get("origin")
    if origin is None:
        cookie_authenticated = any(request.cookies.get(name) for name in _COOKIE_AUTH)
        if cookie_authenticated:
            raise ForbiddenError("A same-origin request is required.")
        return
    if not origin_matches(origin, scheme, host):
        raise ForbiddenError("Cross-origin requests are not allowed.")


def current_user(request: Request, session: SessionDep) -> User:
    settings: Settings = request.app.state.settings
    tokens = TokenManager(settings)
    user = AuthService(settings, session, PasswordManager(settings), tokens).user_by_access_token(
        request.cookies.get("access")
    )
    if user is None:
        raise UnauthorizedError("Authentication is required.")
    return user


UserDep = Annotated[User, Depends(current_user)]


def require_admin(user: UserDep) -> User:
    if user.role.value != "admin":
        raise ForbiddenError("Administrator access is required.")
    return user


AdminDep = Annotated[User, Depends(require_admin)]


def require_reviewer(user: UserDep) -> User:
    """Allow administrators and reviewers; ordinary users stay excluded."""
    if user.role not in STAFF_ROLES:
        raise ForbiddenError("Reviewer access is required.")
    return user


ReviewerDep = Annotated[User, Depends(require_reviewer)]


def access_context(user: UserDep) -> AccessContext:
    return AccessContext(user=user)


def knowledge_base_service(session: SessionDep) -> KnowledgeBaseService:
    return KnowledgeBaseService(session)


def file_store_dependency(request: Request) -> FileStore:
    settings: Settings = request.app.state.settings
    return LocalFileStore(settings.documents_dir, settings.processing_dir)


def processing_queue_dependency(request: Request) -> ProcessingQueue:
    return request.app.state.processing_queue


def document_service_dependency(
    request: Request,
    session: SessionDep,
    file_store: Annotated[FileStore, Depends(file_store_dependency)],
    queue: Annotated[ProcessingQueue, Depends(processing_queue_dependency)],
) -> DocumentLifecycleService:
    return DocumentLifecycleService(request.app.state.settings, session, file_store, queue)


def web_ingest_service_dependency(
    request: Request,
    session: SessionDep,
    file_store: Annotated[FileStore, Depends(file_store_dependency)],
    queue: Annotated[ProcessingQueue, Depends(processing_queue_dependency)],
) -> WebCorpusIngestor:
    return WebCorpusIngestor(request.app.state.settings, session, file_store, queue)


def web_capture_service_dependency(request: Request, session: SessionDep) -> WebCaptureService:
    return WebCaptureService(session, request.app.state.settings)


def document_attention_service_dependency(session: SessionDep) -> DocumentAttentionService:
    return DocumentAttentionService(session)


def chat_review_service_dependency(session: SessionDep) -> ChatReviewService:
    return ChatReviewService(session)


def duplicate_service_dependency(request: Request, session: SessionDep) -> DuplicateService:
    return DuplicateService(session, request.app.state.processing_queue)


def admin_service_dependency(request: Request, session: SessionDep) -> AdminService:
    return AdminService(request.app.state.settings, session)


def llm_provider_dependency(request: Request) -> LlmProvider:
    return request.app.state.llm_provider


def api_rate_limiter_dependency(
    request: Request,
    redis_client: Annotated[Redis, Depends(redis_dependency)],
) -> RateLimiter:
    settings: Settings = request.app.state.settings
    return RateLimiter(redis_client, parse_rate_limit(settings.api_rate_limit), "api")


def public_rate_limiter_dependency(
    request: Request,
    redis_client: Annotated[Redis, Depends(redis_dependency)],
) -> RateLimiter:
    settings: Settings = request.app.state.settings
    return RateLimiter(redis_client, parse_rate_limit(settings.public_rate_limit), "public")


def rag_context(
    request: Request,
    session: SessionDep,
    limiter: Annotated[RateLimiter, Depends(api_rate_limiter_dependency)],
) -> AccessContext:
    """Resolve a cookie user or API key; both share the same SQL filters."""
    limiter.check(request_client_ip(request, request.app.state.settings))
    key = request.headers.get("x-api-key")
    if key:
        return ApiClientService(session).authenticate(key)
    return AccessContext(user=current_user(request, session))


RagContextDep = Annotated[AccessContext, Depends(rag_context)]


def public_context(
    request: Request,
    factory: Annotated[sessionmaker[Session], Depends(session_factory_dependency)],
    limiter: Annotated[RateLimiter, Depends(public_rate_limiter_dependency)],
) -> AccessContext:
    limiter.check(request_client_ip(request, request.app.state.settings))
    session = PublicSessionService.authenticate(factory, request.cookies.get("pubsid"))
    scope = request.app.state.settings.public_chat_kb_id_list
    return AccessContext(public_session=session, scope_kb_ids=scope or None)


PublicContextDep = Annotated[AccessContext, Depends(public_context)]


def api_client_service_dependency(session: SessionDep) -> ApiClientService:
    return ApiClientService(session)


def conversation_service_dependency(request: Request, session: SessionDep) -> ConversationService:
    return ConversationService(request.app.state.settings, session)


def answer_service_dependency(
    request: Request,
    provider: Annotated[LlmProvider, Depends(llm_provider_dependency)],
) -> RagAnswerService:
    settings: Settings = request.app.state.settings
    return create_answer_service(
        config=settings.answer_config, llm_config=settings.llm_config, provider=provider
    )


AnswerServiceDep = Annotated[RagAnswerService, Depends(answer_service_dependency)]


def chat_service_dependency(
    request: Request,
    factory: Annotated[sessionmaker[Session], Depends(session_factory_dependency)],
    retrieval: Annotated[RetrievalService, Depends(retrieval_service_dependency)],
    answers: AnswerServiceDep,
    resolver: Annotated[LlmResolver, Depends(llm_resolver_dependency)],
    cache: Annotated[SemanticCache | None, Depends(semantic_cache_dependency)],
) -> ChatService:
    store: PublicChatStore = request.app.state.public_chat_store
    return ChatService(
        request.app.state.settings, factory, retrieval, answers, store, resolver, cache
    )


def semantic_cache_dependency(
    request: Request,
    provider: Annotated[EmbeddingProvider, Depends(embedding_provider_dependency)],
) -> SemanticCache | None:
    settings: Settings = request.app.state.settings
    if not settings.semantic_cache_enabled:
        return None
    return SemanticCache(request.app.state.redis, settings, provider)


def faq_service_dependency(request: Request, session: SessionDep) -> FaqService:
    return FaqService(session, request.app.state.settings)


def feedback_service_dependency(session: SessionDep) -> FeedbackService:
    return FeedbackService(session)


def uat_service_dependency(
    factory: Annotated[sessionmaker[Session], Depends(session_factory_dependency)],
) -> UatService:
    return UatService(factory)


def llm_registry_service_dependency(session: SessionDep) -> LlmRegistryService:
    return LlmRegistryService(session)


def llm_resolver_dependency(
    request: Request,
    factory: Annotated[sessionmaker[Session], Depends(session_factory_dependency)],
    client: Annotated[httpx.Client, Depends(http_client_dependency)],
) -> LlmResolver:
    return LlmResolver(request.app.state.settings, factory, client)


def public_session_service_dependency(
    request: Request, session: SessionDep
) -> PublicSessionService:
    return PublicSessionService(request.app.state.settings, session)


ChatServiceDep = Annotated[ChatService, Depends(chat_service_dependency)]
