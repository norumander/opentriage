"""In-memory conversation history store.

Provides per-session multi-turn context for classify and synthesize nodes.
Sessions are keyed by session_id and auto-expire after TTL_SECONDS.

Not persistent — sessions are lost on server restart. This is acceptable
for the MVP; a future migration to Redis/PostgreSQL is planned.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

TTL_SECONDS = 3600  # 1 hour
MAX_TURNS_PER_SESSION = 20
DEFAULT_MAX_HISTORY = 5


@dataclass
class ConversationTurn:
    """A single turn in a conversation."""

    deidentified_query: str
    classification: str
    response_summary: str
    timestamp: float = field(default_factory=time.time)


# Module-level store: session_id -> list of turns
_sessions: dict[str, list[ConversationTurn]] = {}
_session_timestamps: dict[str, float] = {}


def _evict_expired() -> None:
    """Remove sessions older than TTL_SECONDS."""
    now = time.time()
    expired = [sid for sid, ts in _session_timestamps.items() if now - ts > TTL_SECONDS]
    for sid in expired:
        _sessions.pop(sid, None)
        _session_timestamps.pop(sid, None)


def get_history(session_id: str, max_turns: int = DEFAULT_MAX_HISTORY) -> list[ConversationTurn]:
    """Return the last N turns for a session, evicting expired sessions first."""
    _evict_expired()
    turns = _sessions.get(session_id, [])
    return turns[-max_turns:]


def add_turn(session_id: str, turn: ConversationTurn) -> None:
    """Append a turn to a session, capping at MAX_TURNS_PER_SESSION."""
    _evict_expired()
    if session_id not in _sessions:
        _sessions[session_id] = []
    _sessions[session_id].append(turn)
    _session_timestamps[session_id] = time.time()
    # Cap at max
    if len(_sessions[session_id]) > MAX_TURNS_PER_SESSION:
        _sessions[session_id] = _sessions[session_id][-MAX_TURNS_PER_SESSION:]


def format_history_for_classify(turns: list[ConversationTurn]) -> str:
    """Format turns as compact context for the classify node.

    Example output:
      User: chest pain when breathing -> SYMPTOM
      User: what about my medications -> MEDICATION
    """
    if not turns:
        return ""
    lines = [f"User: {t.deidentified_query} -> {t.classification}" for t in turns]
    return "\n".join(lines)


def format_history_for_synthesize(turns: list[ConversationTurn]) -> str:
    """Format turns as conversational context for the synthesize node.

    Example output:
      User: chest pain when breathing
      Assistant: Evaluated for acute coronary concerns...
    """
    if not turns:
        return ""
    lines: list[str] = []
    for t in turns:
        lines.append(f"User: {t.deidentified_query}")
        lines.append(f"Assistant: {t.response_summary}")
    return "\n".join(lines)


def reset_store() -> None:
    """Clear all sessions. Used in tests."""
    _sessions.clear()
    _session_timestamps.clear()
