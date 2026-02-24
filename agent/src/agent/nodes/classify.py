"""Classify node — categorize the triage query using an LLM.

Reads: query
Writes: classification
"""

from __future__ import annotations

import os
from typing import Any

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from src.agent.prompts.classification import CLASSIFICATION_SYSTEM_PROMPT
from src.agent.state import QueryClassification
from src.agent.token_counter import get_token_counter

# Haiku for classification: simple 5-category routing task, ~3x faster, ~10x cheaper
CLASSIFY_MODEL = os.getenv("TRIAGE_CLASSIFY_MODEL", "claude-haiku-4-5-20251001")


def _parse_classification(response_text: str) -> QueryClassification:
    """Extract classification enum from LLM response."""
    text = response_text.strip().upper()
    for cls in QueryClassification:
        if cls.value in text:
            return cls
    return QueryClassification.GENERAL


async def classify(state: dict[str, Any]) -> dict[str, Any]:
    """Classify the incoming query into a triage category.

    Uses a lightweight LLM call (Haiku) to determine if the query is about
    symptoms, medications, general health, or out of scope.
    """
    query = state.get("query", "")

    model = ChatAnthropic(model=CLASSIFY_MODEL, max_tokens=100)  # type: ignore[call-arg]
    messages = [
        SystemMessage(content=CLASSIFICATION_SYSTEM_PROMPT),
        HumanMessage(content=f"Classify this query:\n\n{query}"),
    ]

    response = await model.ainvoke(messages)
    classification = _parse_classification(str(response.content))

    # Record token usage for cost tracking
    metadata = getattr(response, "response_metadata", None)
    if isinstance(metadata, dict):
        usage = metadata.get("usage", {})
        if isinstance(usage, dict) and usage:
            counter = get_token_counter()
            counter.record(
                "classify",
                input_tokens=usage.get("input_tokens", 0),
                output_tokens=usage.get("output_tokens", 0),
            )

    return {
        "classification": classification,
    }
