"""Verify LLM node — LLM-as-judge for soft-flag verification.

Reads: tool_results, deidentified_query, classification
Writes: verification_findings (appended), confidence
"""

from __future__ import annotations

import json
from typing import Any

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from src.agent.prompts.verification import VERIFICATION_SYSTEM_PROMPT
from src.agent.state import VerificationFinding, VerificationSeverity


def _parse_verification_response(response_text: str) -> tuple[float, list[VerificationFinding]]:
    """Parse the LLM judge response into confidence score and findings."""
    findings: list[VerificationFinding] = []
    confidence = 0.5  # default if parsing fails

    try:
        result = json.loads(response_text)
        confidence = float(result.get("confidence", 0.5))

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
        findings.append(
            VerificationFinding(
                severity=VerificationSeverity.INFO,
                check_name="verification_parse_error",
                message="Could not parse verification response",
                source="llm_judge",
            )
        )

    return confidence, findings


async def verify_llm(state: dict[str, Any]) -> dict[str, Any]:
    """Run LLM-as-judge verification on the tool results.

    Checks for hallucination, diagnostic language, and completeness.
    Returns a confidence score — below 0.6 triggers early exit.
    """
    deidentified_query = state.get("deidentified_query", "")
    tool_results = state.get("tool_results", [])
    existing_findings = state.get("verification_findings", [])

    tool_summary = json.dumps(tool_results, indent=2, default=str)

    model = ChatAnthropic(model="claude-sonnet-4-20250514", max_tokens=500)  # type: ignore[call-arg]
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
    confidence, new_findings = _parse_verification_response(str(response.content))

    return {
        "verification_findings": existing_findings + new_findings,
        "confidence": confidence,
    }
