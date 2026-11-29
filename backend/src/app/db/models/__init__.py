"""ORM models. Importing this package registers every table on the shared metadata."""

from app.db.models.audit import AuditLog
from app.db.models.auth import ApiClient, ApiClientKb, PublicSession, RefreshToken, User
from app.db.models.catalog import (
    Document,
    DocumentVersion,
    KnowledgeBase,
    PageExtraction,
    ProcessingJob,
)
from app.db.models.chat import Conversation, Message
from app.db.models.rag import Chunk, ChunkEmbedding, DuplicateCandidate, DuplicateDecision

__all__ = [
    "ApiClient",
    "ApiClientKb",
    "AuditLog",
    "Chunk",
    "ChunkEmbedding",
    "Conversation",
    "Document",
    "DocumentVersion",
    "DuplicateCandidate",
    "DuplicateDecision",
    "KnowledgeBase",
    "Message",
    "PageExtraction",
    "ProcessingJob",
    "PublicSession",
    "RefreshToken",
    "User",
]
