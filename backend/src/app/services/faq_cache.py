"""FAQ capture from repeated questions and the Redis semantic answer cache."""

from __future__ import annotations

import json
import math
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256

from redis import Redis
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.models.chat import Faq
from app.schemas.faq import FaqRead
from rag.domain.retrieval import RetrievedChunk
from rag.ports import EmbeddingProvider

_SPACE = re.compile(r"\s+")
_TRAILING = re.compile(r"[\s?.!]+$")

_CACHE_ENTRIES = "semcache:entries"
_CACHE_RECENT = "semcache:recent"


def normalize_question(question: str) -> str:
    """Case-, spacing- and trailing-punctuation-insensitive identity of a question."""
    collapsed = _SPACE.sub(" ", question.strip().lower())
    return _TRAILING.sub("", collapsed)[:500]


def cosine(left: Sequence[float], right: Sequence[float]) -> float:
    """Cosine similarity of two equally sized vectors; 0 when either is empty."""
    if not left or len(left) != len(right):
        return 0.0
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)


class FaqService:
    """Count repeated questions and keep the latest answer as the FAQ response."""

    def __init__(self, session: Session, settings: Settings) -> None:
        self._session = session
        self._settings = settings

    def record(self, question: str, answer: str, sources: list[dict[str, object]]) -> None:
        normalized = normalize_question(question)
        if not normalized or not answer.strip():
            return
        row = self._session.scalar(select(Faq).where(Faq.normalized == normalized))
        if row is None:
            self._session.add(
                Faq(
                    question=question.strip()[:2000],
                    normalized=normalized,
                    answer=answer,
                    sources=sources,
                    hit_count=1,
                )
            )
        else:
            row.hit_count += 1
            row.answer = answer
            row.sources = sources
        self._session.commit()

    def listed(self) -> list[FaqRead]:
        rows = self._session.scalars(
            select(Faq)
            .where(Faq.hit_count >= self._settings.faq_min_hits)
            .order_by(Faq.hit_count.desc(), Faq.question.asc())
        ).all()
        return [
            FaqRead(
                id=row.id,
                question=row.question,
                answer=row.answer,
                sources=row.sources,
                hit_count=row.hit_count,
                updated_at=row.updated_at,
            )
            for row in rows
        ]


@dataclass(frozen=True, slots=True)
class CachedAnswer:
    """One semantically matched previous answer for identical evidence."""

    answer: str
    sources: list[dict[str, object]]
    question: str
    similarity: float


class SemanticCache:
    """Redis-backed semantic answer cache scoped to the exact evidence set.

    Entries are keyed by the retrieved chunk ids: an answer is only reused when
    the same question retrieves the same evidence, so cached text can never
    cross a knowledge-base or role boundary.
    """

    def __init__(self, redis: Redis, settings: Settings, provider: EmbeddingProvider) -> None:
        self._redis = redis
        self._settings = settings
        self._provider = provider

    def lookup(self, question: str, chunks: Sequence[RetrievedChunk]) -> CachedAnswer | None:
        scope = _scope(chunks)
        if scope is None or not question.strip():
            return None
        vector = self._provider.embed_query(question)
        best: CachedAnswer | None = None
        for raw in self._redis.hvals(_CACHE_ENTRIES):
            entry = _entry(raw)
            if entry is None or entry["scope"] != scope:
                continue
            similarity = cosine(vector, entry["embedding"])
            if similarity < self._settings.semantic_cache_threshold:
                continue
            if best is None or similarity > best.similarity:
                best = CachedAnswer(
                    answer=entry["answer"],
                    sources=entry["sources"],
                    question=entry["question"],
                    similarity=similarity,
                )
        return best

    def store(
        self,
        question: str,
        chunks: Sequence[RetrievedChunk],
        answer: str,
        sources: list[dict[str, object]],
    ) -> None:
        scope = _scope(chunks)
        if scope is None or not answer.strip():
            return
        key = sha256(f"{scope}|{normalize_question(question)}".encode()).hexdigest()
        payload = json.dumps(
            {
                "question": question.strip()[:2000],
                "embedding": list(self._provider.embed_query(question)),
                "answer": answer,
                "sources": sources,
                "scope": scope,
                "stored_at": datetime.now(UTC).isoformat(),
            }
        )
        pipe = self._redis.pipeline()
        pipe.hset(_CACHE_ENTRIES, key, payload)
        pipe.zadd(_CACHE_RECENT, {key: datetime.now(UTC).timestamp()})
        pipe.expire(_CACHE_ENTRIES, self._settings.semantic_cache_ttl_sec)
        pipe.expire(_CACHE_RECENT, self._settings.semantic_cache_ttl_sec)
        pipe.execute()
        self._trim()

    def _trim(self) -> None:
        overflow = self._redis.zcard(_CACHE_RECENT) - self._settings.semantic_cache_max_entries
        if overflow <= 0:
            return
        stale = self._redis.zrange(_CACHE_RECENT, 0, overflow - 1)
        pipe = self._redis.pipeline()
        for key in stale:
            pipe.hdel(_CACHE_ENTRIES, key)
            pipe.zrem(_CACHE_RECENT, key)
        pipe.execute()


def _scope(chunks: Sequence[RetrievedChunk]) -> str | None:
    """Evidence identity: answers may only be reused for the same chunk set."""
    if not chunks:
        return None
    return ",".join(sorted(str(chunk.chunk_id) for chunk in chunks))


def _entry(raw: bytes | str) -> dict[str, object] | None:
    try:
        payload = json.loads(raw)
    except (TypeError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    embedding = payload.get("embedding")
    answer = payload.get("answer")
    scope = payload.get("scope")
    if not isinstance(embedding, list) or not isinstance(answer, str) or not isinstance(scope, str):
        return None
    sources = payload.get("sources")
    question = payload.get("question")
    return {
        "embedding": [float(value) for value in embedding],
        "answer": answer,
        "sources": sources if isinstance(sources, list) else [],
        "scope": scope,
        "question": question if isinstance(question, str) else "",
    }


__all__ = [
    "CachedAnswer",
    "FaqService",
    "SemanticCache",
    "cosine",
    "normalize_question",
]
