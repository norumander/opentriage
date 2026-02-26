"""Verify LLM node — LLM-as-judge for soft-flag verification.

Reads: tool_results, deidentified_query, classification
Writes: verification_findings (appended), confidence
"""

from __future__ import annotations

import json
import os
from typing import Any

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from src.agent.prompts.verification import VERIFICATION_SYSTEM_PROMPT
from src.agent.state import SystemError, VerificationFinding, VerificationSeverity
from src.agent.token_counter import get_token_counter
from src.verification.llm_judge import check_source_attribution

VERIFY_MODEL = os.getenv("TRIAGE_VERIFY_MODEL", "claude-sonnet-4-20250514")


def _parse_verification_response(
    response_text: str,
) -> tuple[float, list[VerificationFinding], list[SystemError], bool]:
    """Parse the LLM judge response into confidence score, findings, errors.

    Returns:
        (confidence, findings, system_errors, confidence_assessed)
    """
    findings: list[VerificationFinding] = []
    system_errors: list[SystemError] = []
    confidence = 0.0  # safe default — parse failure → refuse to triage
    confidence_assessed = False

    try:
        result = json.loads(response_text)
        confidence = float(result.get("confidence", 0.0))
        confidence_assessed = True

        for flag in result.get("flags", []):
            findings.append(
                VerificationFinding(
                    severity=VerificationSeverity.SOFT_FLAG,
                    check_name=flag.get("check", "llm_judge"),
                    message=flag.get("message", ""),
                    details=flag,
                    source="llm_judge",
                )
            )
    except (json.JSONDecodeError, ValueError, TypeError):
        confidence = 0.0
        confidence_assessed = False
        system_errors.append(
            SystemError(
                error_type="parse_error",
                node="verify_llm",
                message="Could not parse verification response — refusing to triage",
            )
        )

    return confidence, findings, system_errors, confidence_assessed


async def verify_llm(state: dict[str, Any]) -> dict[str, Any]:
    """Run LLM-as-judge verification on the tool results.

    Checks for hallucination, diagnostic language, and completeness.
    Returns a confidence score — below 0.6 triggers early exit.
    """
    deidentified_query = state.get("deidentified_query", "")
    tool_results = state.get("tool_results", [])
    existing_findings = state.get("verification_findings", [])

    tool_summary = json.dumps(tool_results, indent=2, default=str)

    model = ChatAnthropic(model=VERIFY_MODEL, max_tokens=500)  # type: ignore[call-arg]
    messages = [
        SystemMessage(content=VERIFICATION_SYSTEM_PROMPT),
        HumanMessage(
            content=(
                f"Query: {deidentified_query}\n\n"
                f"Tool results:\n{tool_summary}\n\n"
                "Evaluate and respond with JSON."
            )
        ),
    ]

    response = await model.ainvoke(messages)
    confidence, new_findings, new_errors, assessed = _parse_verification_response(
        str(response.content)
    )

    # Record token usage for cost tracking
    metadata = getattr(response, "response_metadata", None)
    if isinstance(metadata, dict):
        usage = metadata.get("usage", {})
        if isinstance(usage, dict) and usage:
            counter = get_token_counter()
            counter.record(
                "verify_llm",
                input_tokens=usage.get("input_tokens", 0),
                output_tokens=usage.get("output_tokens", 0),
            )

    # Run source attribution check on available citations
    citations = state.get("citations", [])
    unattributed = check_source_attribution(deidentified_query, citations)
    for claim in unattributed:
        new_findings.append(
            VerificationFinding(
                severity=VerificationSeverity.SOFT_FLAG,
                check_name="source_attribution",
                message=claim,
                source="llm_judge",
            )
        )

    existing_errors = state.get("system_errors", [])

    return {
        "verification_findings": existing_findings + new_findings,
        "confidence": confidence,
        "confidence_assessed": assessed,
        "system_errors": existing_errors + new_errors,
    }
