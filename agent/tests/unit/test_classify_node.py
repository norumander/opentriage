"""Tests for the classify graph node."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.agent.nodes.classify import _parse_classification, classify
from src.agent.state import QueryClassification


class TestParseClassification:
    """Test the classification enum parser."""

    def test_parses_symptom(self) -> None:
        assert _parse_classification("SYMPTOM") == QueryClassification.SYMPTOM

    def test_parses_medication(self) -> None:
        assert _parse_classification("MEDICATION") == QueryClassification.MEDICATION

    def test_parses_general(self) -> None:
        assert _parse_classification("GENERAL") == QueryClassification.GENERAL

    def test_parses_out_of_scope(self) -> None:
        assert _parse_classification("OUT_OF_SCOPE") == QueryClassification.OUT_OF_SCOPE

    def test_parses_unsafe(self) -> None:
        assert _parse_classification("UNSAFE") == QueryClassification.UNSAFE

    def test_case_insensitive_lowered_text(self) -> None:
        assert _parse_classification("  symptom  ") == QueryClassification.SYMPTOM

    def test_embedded_in_sentence(self) -> None:
        assert (
            _parse_classification("I classify this as MEDICATION query")
            == QueryClassification.MEDICATION
        )

    def test_unknown_defaults_to_general(self) -> None:
        assert _parse_classification("unknown_category") == QueryClassification.GENERAL

    def test_empty_string_defaults_to_general(self) -> None:
        assert _parse_classification("") == QueryClassification.GENERAL


class TestClassifyNode:
    """Test the classify graph node function."""

    def _mock_llm(self, response_text: str) -> MagicMock:
        mock_response = AsyncMock()
        mock_response.content = response_text
        mock_response.response_metadata = {"usage": {"input_tokens": 50, "output_tokens": 10}}
        mock_instance = MagicMock()
        mock_instance.ainvoke = AsyncMock(return_value=mock_response)
        return MagicMock(return_value=mock_instance)

    @pytest.mark.asyncio
    async def test_returns_classification(self) -> None:
        with patch("src.agent.nodes.classify.ChatAnthropic", self._mock_llm("SYMPTOM")):
            result = await classify({"query": "I have chest pain"})
        assert result["classification"] == QueryClassification.SYMPTOM

    @pytest.mark.asyncio
    async def test_defaults_to_general_on_garbage(self) -> None:
        with patch("src.agent.nodes.classify.ChatAnthropic", self._mock_llm("????")):
            result = await classify({"query": "test"})
        assert result["classification"] == QueryClassification.GENERAL

    @pytest.mark.asyncio
    async def test_empty_query_classified(self) -> None:
        with patch("src.agent.nodes.classify.ChatAnthropic", self._mock_llm("GENERAL")):
            result = await classify({"query": ""})
        assert result["classification"] == QueryClassification.GENERAL
