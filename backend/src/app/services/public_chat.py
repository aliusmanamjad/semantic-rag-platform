"""Process-local, session-scoped public chat transcript storage."""

from __future__ import annotations

import threading
import uuid

from rag.domain.answer import ChatTurn


class PublicChatStore:
    """In-memory transcript keyed by public-session ID; no global mutable state."""

    def __init__(self, max_turns: int) -> None:
        self._max_turns = max_turns
        self._entries: dict[uuid.UUID, list[ChatTurn]] = {}
        self._lock = threading.Lock()

    def history(self, session_id: uuid.UUID) -> tuple[ChatTurn, ...]:
        """Return a immutable snapshot of the active session transcript."""
        with self._lock:
            return tuple(self._entries.get(session_id, ()))

    def append(self, session_id: uuid.UUID, *turns: ChatTurn) -> None:
        """Append turns while bounding memory to the configured history window."""
        with self._lock:
            current = self._entries.setdefault(session_id, [])
            current.extend(turns)
            limit = max(self._max_turns * 2, 2)
            if len(current) > limit:
                del current[:-limit]

    def clear(self, session_id: uuid.UUID) -> None:
        """Forget one session's transcript."""
        with self._lock:
            self._entries.pop(session_id, None)


__all__ = ["PublicChatStore"]
