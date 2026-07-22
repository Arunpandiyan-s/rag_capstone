"""
Chat history log.

Backs GET /history and POST /clear with a simple in-process store of
question/answer pairs per `session_id`.

Important distinction: this is a plain LOG for display purposes. It is
NOT fed back into the LLM as conversational context -- that's
"conversation memory" (Phase 3 of the roadmap, intentionally not
implemented yet). Because storage is in-memory, history is lost on
restart; Phase 1 (PostgreSQL) is where this becomes durable.
"""

import logging
import threading
from collections import defaultdict, deque
from datetime import datetime, timezone

from app.core.constants import MAX_HISTORY_MESSAGES_PER_SESSION
from app.schemas.history_schema import ChatMessage

logger = logging.getLogger(__name__)


class ChatHistoryStore:
    """Thread-safe, in-memory chat history log keyed by session_id."""

    def __init__(self) -> None:
        self._sessions: dict[str, deque[ChatMessage]] = defaultdict(
            lambda: deque(maxlen=MAX_HISTORY_MESSAGES_PER_SESSION)
        )
        self._lock = threading.Lock()

    def add_message(self, session_id: str, question: str, answer: str) -> None:
        """Append a question/answer pair to a session's history."""
        message = ChatMessage(
            question=question,
            answer=answer,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
        with self._lock:
            self._sessions[session_id].append(message)

    def get_history(self, session_id: str) -> list[ChatMessage]:
        """Return all logged messages for a session, oldest first."""
        with self._lock:
            return list(self._sessions.get(session_id, []))

    def clear(self, session_id: str) -> None:
        """Clear the history for a single session."""
        with self._lock:
            self._sessions.pop(session_id, None)
        logger.info("Cleared history for session_id=%s", session_id)

    def clear_all(self) -> None:
        """Clear history for every session."""
        with self._lock:
            self._sessions.clear()
        logger.info("Cleared history for all sessions")
