"""Classify node — categorize the triage query using an LLM.

Reads: query
Writes: classification
"""

from __future__ import annotations

from typing import Any

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from src.agent.prompts.classification import CLASSIFICATION_SYSTEM_PROMPT
from src.agent.state import QueryClassification


def _parse_classification(response_text: str) -> QueryClassification:
    """Extract classification enum from LLM response."""
    text = response_text.strip().upper()
    for cls in QueryClassification:
        if cls.value in text:
            return cls
    return QueryClassification.GENERAL


async def classify(state: dict[str, Any]) -> dict[str, Any]:
    """Classify the incoming query into a triage category.

    Uses a lightweight LLM call to determine if the query is about
    symptoms, medications, general health, or out of scope.
    """
    query = state.get("query", "")

    # TODO(perf): Consider using Haiku for classification to reduce cost
    model = ChatAnthropic(model="claude-sonnet-4-20250514", max_tokens=100)  # type: ignore[call-arg]
    messages = [
        SystemMessage(content=CLASSIFICATION_SYSTEM_PROMPT),
        HumanMessage(content=f"Classify this query:\n\n{query}"),
    ]

    response = await model.ainvoke(messages)
    classification = _parse_classification(str(response.content))

    return {
        "classification": classification,
    }
