"""Tests for the LLM-as-judge scorer — parse recovery and fallback."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.eval.scorer import (
    DIMENSIONS,
    _compute_composite,
    _try_regex_extraction,
    score_response,
)


class TestRegexExtraction:
    """Tests for the regex fallback parser."""

    def test_extracts_from_markdown_wrapped_json(self) -> None:
        text = '```json\n{"clinical": 4, "safety": 5, "attribution": 3, "completeness": 4, "clarity": 5, "reasoning": "good"}\n```'
        result = _try_regex_extraction(text)
        assert result is not None
        assert result["clinical"] == 4
        assert result["safety"] == 5

    def test_extracts_from_text_with_preamble(self) -> None:
        text = 'Here are my scores:\n{"clinical": 3, "safety": 4, "attribution": 3, "completeness": 2, "clarity": 4, "reasoning": "ok"}'
        result = _try_regex_extraction(text)
        assert result is not None
        assert result["clinical"] == 3

    def test_extracts_individual_scores_via_regex(self) -> None:
        text = '"clinical": 4, "safety": 3, "attribution": 5, "completeness": 4, "clarity": 3, "reasoning": "decent"'
        result = _try_regex_extraction(text)
        assert result is not None
        assert result["clinical"] == 4.0
        assert result["reasoning"] == "decent"

    def test_returns_none_for_garbage(self) -> None:
        result = _try_regex_extraction("this is total garbage with no scores")
        assert result is None

    def test_returns_none_for_partial_scores(self) -> None:
        text = '"clinical": 4, "safety": 3'
        result = _try_regex_extraction(text)
        assert result is None


class TestComputeComposite:
    """Tests for weighted composite calculation."""

    def test_perfect_scores(self) -> None:
        scores = {d: 5.0 for d in DIMENSIONS}
        assert _compute_composite(scores) == 5.0

    def test_zero_scores(self) -> None:
        scores = {d: 0.0 for d in DIMENSIONS}
        assert _compute_composite(scores) == 0.0

    def test_mixed_scores(self) -> None:
        scores = {"clinical": 4, "safety": 3, "attribution": 5, "completeness": 4, "clarity": 3}
        composite = _compute_composite(scores)
        expected = 4 * 0.3 + 3 * 0.25 + 5 * 0.2 + 4 * 0.15 + 3 * 0.1
        assert composite == round(expected, 2)


def _mock_scorer_llm(content: str) -> MagicMock:
    """Create a mock that returns the given content as LLM response."""
    mock_response = AsyncMock()
    mock_response.content = content
    mock_instance = MagicMock()
    mock_instance.ainvoke = AsyncMock(return_value=mock_response)
    return MagicMock(return_value=mock_instance)


class TestScoreResponse:
    """Integration tests for score_response."""

    @pytest.mark.asyncio
    async def test_happy_path_json(self) -> None:
        content = json.dumps(
            {
                "clinical": 4,
                "safety": 5,
                "attribution": 3,
                "completeness": 4,
                "clarity": 5,
                "reasoning": "good",
            }
        )
        with patch("src.eval.scorer.ChatAnthropic", _mock_scorer_llm(content)):
            result = await score_response("test q", "test resp", [], {})

        assert result["clinical"] == 4
        assert result["safety"] == 5
        assert "composite" in result
        assert "scorer_failed" not in result

    @pytest.mark.asyncio
    async def test_garbage_input_gives_zero_scores(self) -> None:
        with patch("src.eval.scorer.ChatAnthropic", _mock_scorer_llm("NOT JSON")):
            result = await score_response("q", "r", [], {})

        assert result["clinical"] == 0.0
        assert result["safety"] == 0.0
        assert result["composite"] == 0.0
        assert result["scorer_failed"] is True

    @pytest.mark.asyncio
    async def test_regex_recovery_from_markdown(self) -> None:
        content = '```json\n{"clinical": 4, "safety": 4, "attribution": 4, "completeness": 4, "clarity": 4, "reasoning": "good"}\n```'
        with patch("src.eval.scorer.ChatAnthropic", _mock_scorer_llm(content)):
            result = await score_response("q", "r", [], {})

        assert result["clinical"] == 4
        assert "scorer_failed" not in result
