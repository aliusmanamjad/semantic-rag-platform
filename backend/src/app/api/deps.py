from __future__ import annotations

from typing import Annotated
from urllib.parse import urlsplit

import httpx
from fastapi import Depends, Request
from redis import Redis
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.rate_limit import RateLimiter, client_ip, parse_rate_limit
from app.core.security import PasswordManager, TokenManager
from app.db.models.auth import User
from app.db.session import get_session
from app.services.access import AccessContext
from app.services.admin import AdminService
from app.services.api_clients import ApiClientService
from app.services.auth import AuthService
from app.services.catalog import KnowledgeBaseService
from app.services.chat import ChatService
from app.services.conversations import ConversationService
from app.services.document_actions import DocumentLifecycleService
from app.services.duplicates import DuplicateService
from app.services.ops import ReadinessService
from app.services.public_chat import PublicChatStore
from app.services.public_sessions import PublicSessionService
from app.services.retrieval import RetrievalService
from rag.domain.errors import ForbiddenError, UnauthorizedError
from rag.ports import EmbeddingProvider, FileStore, LlmProvider, LocalFileStore, ProcessingQueue
from rag.services import create_answer_service
from rag.services.answer import AnswerService as RagAnswerService

_UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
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
) -> RetrievalService:
    return RetrievalService(request.app.state.settings, factory, provider)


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


def assert_same_origin(
    request: Request,
    settings: Annotated[Settings, Depends(settings_dependency)],
) -> None:
    """Reject cross-origin unsafe requests; cookie auth needs CSRF defence.

    A trusted same-origin reverse proxy changes `Host` to the backend but keeps
    the browser `Origin`; Next.js sends the original host in `x-forwarded-host`.
    Trust that header only when explicitly configured, never by default.
    """
    if request.method not in _UNSAFE_METHODS:
        return
    origin = request.headers.get("origin")
    if origin is None:
        return
    host = request.headers.get("host", "")
    if settings.trust_proxy_headers:
        forwarded = request.headers.get("x-forwarded-host", "")
        host = forwarded.split(",", 1)[0].strip() or host
    if urlsplit(origin).netloc.lower() != host.lower():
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
    limiter.check(client_ip(dict(request.headers), request.client.host if request.client else None))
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
    limiter.check(client_ip(dict(request.headers), request.client.host if request.client else None))
    session = PublicSessionService.authenticate(factory, request.cookies.get("pubsid"))
    return AccessContext(public_session=session)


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
) -> ChatService:
    store: PublicChatStore = request.app.state.public_chat_store
    return ChatService(request.app.state.settings, factory, retrieval, answers, store)


def public_session_service_dependency(
    request: Request, session: SessionDep
) -> PublicSessionService:
    return PublicSessionService(request.app.state.settings, session)


ChatServiceDep = Annotated[ChatService, Depends(chat_service_dependency)]
