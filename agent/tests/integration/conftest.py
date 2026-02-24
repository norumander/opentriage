"""Integration test fixtures — mock LLM and FHIR for full graph execution."""

from __future__ import annotations

import json
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.agent.graph import reset_compiled_graph
from tools.registry import configure_tools, reset_registry

# All modules that import ChatAnthropic and need patching
_LLM_PATCH_TARGETS = [
    "src.agent.nodes.classify.ChatAnthropic",
    "src.agent.nodes.verify_llm.ChatAnthropic",
    "src.agent.nodes.synthesize.ChatAnthropic",
    "tools.external.triage_urgency.ChatAnthropic",
]


@pytest.fixture(autouse=True)
def _reset_graph() -> Any:
    """Reset compiled graph cache between tests."""
    reset_compiled_graph()
    yield
    reset_compiled_graph()


@pytest.fixture()
def mock_tools(mock_fhir_client: Any) -> Any:
    """Configure tool registry with mock FHIR client."""
    configure_tools(fhir_client=mock_fhir_client)
    yield
    reset_registry()


def _mock_llm_response(messages: Any, **kwargs: Any) -> AsyncMock:
    """Route mock LLM responses based on system prompt content."""
    system_content = ""
    for msg in messages:
        if hasattr(msg, "content") and hasattr(msg, "type") and msg.type == "system":
            system_content = str(msg.content).lower()
            break

    content: str
    if "classif" in system_content:
        content = "SYMPTOM"
    elif "synthe" in system_content or "decision support" in system_content:
        content = (
            "## Triage Assessment\n"
            "Patient presents with symptoms consistent with urgent evaluation.\n\n"
            "## Key Findings\n"
            "- Active conditions noted from EHR\n"
            "- Current medications reviewed\n\n"
            "## Considerations\n"
            "- Consider evaluation for reported symptoms\n\n"
            "## Urgency Indicator\n"
            "Urgent — evaluation within 1 hour recommended.\n\n"
            "## Data Sources\n"
            "- Patient/946da617-1234-5678-9abc-def012345678\n\n"
            "---\n"
            "*This is decision support only. Clinical judgment should guide all actions.*"
        )
    elif "urgency" in system_content:
        content = json.dumps(
            {
                "urgency_level": "urgent",
                "reasoning": "Symptoms suggest urgent evaluation needed",
                "recommended_timeframe": "Within 1 hour",
                "red_flags": ["chest pain"],
                "confidence": 0.85,
            }
        )
    elif "verif" in system_content or "judge" in system_content:
        content = json.dumps(
            {
                "confidence": 0.82,
                "flags": [],
            }
        )
    else:
        content = "GENERAL"

    mock_resp = AsyncMock()
    mock_resp.content = content
    return mock_resp


def _make_mock_cls() -> MagicMock:
    """Create a mock ChatAnthropic class that returns mocked instances."""
    mock_instance = MagicMock()
    mock_instance.ainvoke = AsyncMock(side_effect=_mock_llm_response)

    mock_cls = MagicMock(return_value=mock_instance)
    return mock_cls


@pytest.fixture()
def mock_llm() -> Any:
    """Patch ChatAnthropic at every import location to return mock responses."""
    mock_cls = _make_mock_cls()

    patches = [patch(target, mock_cls) for target in _LLM_PATCH_TARGETS]
    for p in patches:
        p.start()
    yield mock_cls
    for p in patches:
        p.stop()
