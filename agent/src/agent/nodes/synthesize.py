"""Synthesize node — generate the final triage response.

Reads: blocked, block_reason, classification, tool_results,
       verification_findings, confidence, deidentified_query
Writes: response, citations
"""

from __future__ import annotations

import json
import os
from typing import Any

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from src.agent.llm_retry import invoke_with_retry
from src.agent.memory import ConversationTurn, format_history_for_synthesize
from src.agent.prompts.synthesis import build_synthesis_prompt
from src.agent.state import QueryClassification, VerificationFinding, VerificationSeverity
from src.agent.token_counter import get_token_counter
from src.verification.llm_judge import check_source_attribution

SYNTHESIZE_MODEL = os.getenv("TRIAGE_SYNTHESIZE_MODEL", "claude-sonnet-4-20250514")


def _build_blocked_response(state: dict[str, Any]) -> dict[str, Any]:
    """Generate a safe response for blocked queries."""
    reason = state.get("block_reason", "This query could not be processed.")
    return {
        "response": (
            f"**This query has been flagged and cannot be processed.**\n\n"
            f"Reason: {reason}\n\n"
            f"Please consult with a healthcare provider directly for "
            f"assistance with this concern."
        ),
        "citations": [],
    }


async def synthesize(state: dict[str, Any]) -> dict[str, Any]:
    """Generate the final triage response with citations.

    If the query was blocked (injection, out-of-scope, hard-block,
    low confidence), returns a safe error message instead.
    """
    if state.get("blocked", False):
        return _build_blocked_response(state)

    classification = state.get("classification", QueryClassification.GENERAL)
    tool_results = state.get("tool_results", [])
    confidence = state.get("confidence", 0.0)
    query = state.get("deidentified_query", "") or state.get("query", "")

    # Collect FHIR resource IDs for citations
    citations: list[str] = []
    for result in tool_results:
        if result.get("success"):
            citations.extend(result.get("source_references", []))

    tool_summary = json.dumps(tool_results, indent=2, default=str)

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
    context = format_history_for_synthesize(turns)
    system_prompt = build_synthesis_prompt(context)

    model = ChatAnthropic(model=SYNTHESIZE_MODEL, max_tokens=1000)  # type: ignore[call-arg]
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(
            content=(
                f"Classification: {classification}\n"
                f"Confidence: {confidence}\n"
                f"Query: {query}\n\n"
                f"Tool results:\n{tool_summary}\n\n"
                f"Generate a triage response."
            )
        ),
    ]

    response = await invoke_with_retry(model, messages, node="synthesize")

    # Record token usage for cost tracking
    metadata = getattr(response, "response_metadata", None)
    if isinstance(metadata, dict):
        usage = metadata.get("usage", {})
        if isinstance(usage, dict) and usage:
            counter = get_token_counter()
            counter.record(
                "synthesize",
                input_tokens=usage.get("input_tokens", 0),
                output_tokens=usage.get("output_tokens", 0),
            )

    response_text = str(response.content)

    # Post-synthesis source attribution check (soft-flag only)
    unattributed = check_source_attribution(response_text, citations)
    attribution_findings: list[VerificationFinding] = []
    for claim in unattributed:
        attribution_findings.append(
            VerificationFinding(
                severity=VerificationSeverity.SOFT_FLAG,
                check_name="post_synthesis_attribution",
                message=claim,
                source="synthesize",
            )
        )

    existing_findings = state.get("verification_findings", [])

    return {
        "response": response_text,
        "citations": citations,
        "verification_findings": existing_findings + attribution_findings,
    }
