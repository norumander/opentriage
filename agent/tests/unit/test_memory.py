"""Tests for the in-memory conversation history store."""

from __future__ import annotations

import time
from unittest.mock import patch

from src.agent.memory import (
    ConversationTurn,
    add_turn,
    format_history_for_classify,
    format_history_for_synthesize,
    get_history,
    reset_store,
)


def _make_turn(
    query: str = "test query",
    classification: str = "SYMPTOM",
    summary: str = "test summary",
    timestamp: float | None = None,
) -> ConversationTurn:
    return ConversationTurn(
        deidentified_query=query,
        classification=classification,
        response_summary=summary,
        timestamp=timestamp or time.time(),
    )


class TestMemoryStore:
    """Tests for add_turn / get_history round-trip."""

    def setup_method(self) -> None:
        reset_store()

    def test_add_and_get_round_trip(self) -> None:
        turn = _make_turn()
        add_turn("sess-1", turn)
        history = get_history("sess-1")
        assert len(history) == 1
        assert history[0].deidentified_query == "test query"

    def test_get_empty_session(self) -> None:
        assert get_history("nonexistent") == []

    def test_max_turns_cap(self) -> None:
        for i in range(25):
            add_turn("sess-cap", _make_turn(query=f"q{i}"))
        history = get_history("sess-cap", max_turns=100)
        assert len(history) == 20  # MAX_TURNS_PER_SESSION

    def test_get_history_returns_last_n(self) -> None:
        for i in range(10):
            add_turn("sess-n", _make_turn(query=f"q{i}"))
        history = get_history("sess-n", max_turns=3)
        assert len(history) == 3
        assert history[0].deidentified_query == "q7"
        assert history[2].deidentified_query == "q9"

    def test_ttl_eviction(self) -> None:
        old_time = time.time() - 7200  # 2 hours ago
        with patch("src.agent.memory.time") as mock_time:
            mock_time.time.return_value = old_time
            add_turn("old-sess", _make_turn(timestamp=old_time))

        # Now with current time, the session should be evicted
        history = get_history("old-sess")
        assert len(history) == 0

    def test_reset_clears_all(self) -> None:
        add_turn("sess-a", _make_turn())
        add_turn("sess-b", _make_turn())
        reset_store()
        assert get_history("sess-a") == []
        assert get_history("sess-b") == []


class TestFormatHelpers:
    """Tests for format_history_for_classify and format_history_for_synthesize."""

    def test_classify_format_empty(self) -> None:
        assert format_history_for_classify([]) == ""

    def test_classify_format_single_turn(self) -> None:
        turns = [_make_turn(query="chest pain", classification="SYMPTOM")]
        result = format_history_for_classify(turns)
        assert result == "User: chest pain -> SYMPTOM"

    def test_classify_format_multiple_turns(self) -> None:
        turns = [
            _make_turn(query="chest pain", classification="SYMPTOM"),
            _make_turn(query="my medications", classification="MEDICATION"),
        ]
        result = format_history_for_classify(turns)
        lines = result.split("\n")
        assert len(lines) == 2
        assert "-> SYMPTOM" in lines[0]
        assert "-> MEDICATION" in lines[1]

    def test_synthesize_format_empty(self) -> None:
        assert format_history_for_synthesize([]) == ""

    def test_synthesize_format_single_turn(self) -> None:
        turns = [_make_turn(query="chest pain", summary="Evaluated for ACS")]
        result = format_history_for_synthesize(turns)
        assert "User: chest pain" in result
        assert "Assistant: Evaluated for ACS" in result

    def test_synthesize_format_multiple_turns(self) -> None:
        turns = [
            _make_turn(query="q1", summary="s1"),
            _make_turn(query="q2", summary="s2"),
        ]
        result = format_history_for_synthesize(turns)
        lines = result.split("\n")
        assert len(lines) == 4  # User/Assistant pairs
