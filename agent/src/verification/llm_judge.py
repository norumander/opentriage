"""LLM-as-judge verification — soft-flag tier.

Uses a second LLM call to evaluate the draft triage response for
hallucination, diagnostic language, and source attribution.
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

logger = logging.getLogger(__name__)

JUDGE_MODEL = os.getenv("TRIAGE_JUDGE_MODEL", "claude-sonnet-4-20250514")


async def detect_hallucination(
    response_text: str,
    tool_results: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Check if the response contains claims not supported by tool results.

    Returns list of flagged claims with explanations.
    """
    model = ChatAnthropic(model=JUDGE_MODEL, max_tokens=300)  # type: ignore[call-arg]
    messages = [
        SystemMessage(
            content=(
                "You are a fact-checker. Compare the response against the tool results. "
                "Identify any claims in the response that are NOT supported by the data. "
                'Respond with JSON: {"hallucinations": [{"claim": str, "reason": str}]}'
            )
        ),
        HumanMessage(
            content=(
                f"Response to check:\n{response_text}\n\n"
                f"Source data:\n{json.dumps(tool_results, default=str)}"
            )
        ),
    ]

    result = await model.ainvoke(messages)
    try:
        parsed: dict[str, Any] = json.loads(str(result.content))
        return parsed.get("hallucinations", [])  # type: ignore[no-any-return]
    except (json.JSONDecodeError, TypeError):
        return []


async def score_confidence(
    query: str,
    tool_results: list[dict[str, Any]],
) -> float:
    """Score confidence in the triage assessment (0.0-1.0).

    Considers data completeness, source availability, and query clarity.
    """
    model = ChatAnthropic(model=JUDGE_MODEL, max_tokens=100)  # type: ignore[call-arg]
    messages = [
        SystemMessage(
            content=(
                "Score confidence in providing a triage assessment (0.0-1.0). "
                "Consider: data completeness, source reliability, query clarity. "
                'Respond with ONLY a JSON object: {"confidence": 0.X, "reason": "..."}'
            )
        ),
        HumanMessage(
            content=(f"Query: {query}\nAvailable data: {json.dumps(tool_results, default=str)}")
        ),
    ]

    result = await model.ainvoke(messages)
    try:
        parsed: dict[str, Any] = json.loads(str(result.content))
        return float(parsed.get("confidence", 0.5))
    except (json.JSONDecodeError, TypeError, ValueError):
        return 0.5


def check_source_attribution(
    response_text: str,
    available_references: list[str],
) -> list[str]:
    """Check that clinical claims reference available data sources.

    Returns list of claims that lack source attribution.
    """
    unattributed: list[str] = []

    if not available_references:
        if len(response_text) > 100:
            unattributed.append(
                "Response contains clinical content but no source references available"
            )
        return unattributed

    # Check if any FHIR references are mentioned in the response
    refs_mentioned = sum(1 for ref in available_references if ref in response_text)
    if refs_mentioned == 0 and len(response_text) > 200:
        unattributed.append("Response does not reference any of the available FHIR resources")

    return unattributed
