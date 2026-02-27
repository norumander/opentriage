"""Classify node — categorize the triage query using an LLM.

Reads: query
Writes: classification
"""

from __future__ import annotations

import os
from typing import Any

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from src.agent.llm_retry import invoke_with_retry
from src.agent.memory import ConversationTurn, format_history_for_classify
from src.agent.prompts.classification import build_classify_prompt
from src.agent.state import QueryClassification, SystemError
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

    # Build conversation context from history if available
    history_dicts = state.get("conversation_history", [])
    turns = [
        ConversationTurn(
            deidentified_query=h.get("deidentified_query", ""),
            classification=h.get("classification", ""),
            response_summary=h.get("response_summary", ""),
        )
        for h in history_dicts
    ]
    context = format_history_for_classify(turns)
    system_prompt = build_classify_prompt(context)

    model = ChatAnthropic(model=CLASSIFY_MODEL, max_tokens=100)  # type: ignore[call-arg]
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"Classify this query:\n\n{query}"),
    ]

    try:
        response = await invoke_with_retry(model, messages, node="classify")
    except Exception:
        # Graceful fallback: default to GENERAL with a system error
        return {
            "classification": QueryClassification.GENERAL,
            "system_errors": [
                SystemError(
                    error_type="llm_failure",
                    node="classify",
                    message="Classification LLM call failed after retries, defaulting to GENERAL",
                )
            ],
        }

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
