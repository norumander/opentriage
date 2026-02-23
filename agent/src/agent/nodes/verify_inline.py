"""Verify inline node — deterministic safety checks (hard-blocks).

Reads: tool_results, classification
Writes: verification_findings, has_hard_block, blocked, block_reason
"""

from __future__ import annotations

from typing import Any

from src.agent.state import VerificationFinding, VerificationSeverity


def _check_drug_interactions(tool_results: list[dict[str, Any]]) -> list[VerificationFinding]:
    """Check for major drug-drug interactions in tool results."""
    findings: list[VerificationFinding] = []

    for result in tool_results:
        if result.get("tool_name") != "drug_interactions":
            continue
        if not result.get("success"):
            continue

        data = result.get("data", {})
        if data.get("has_major_interaction"):
            for interaction in data.get("interactions", []):
                if interaction.get("severity") == "major":
                    findings.append(VerificationFinding(
                        severity=VerificationSeverity.HARD_BLOCK,
                        check_name="drug_interaction_major",
                        message=(
                            f"Major interaction between {interaction.get('drug_a', '?')} "
                            f"and {interaction.get('drug_b', '?')}: "
                            f"{interaction.get('description', 'Unknown')}"
                        ),
                        details=interaction,
                        source="inline",
                    ))

    return findings


def _check_allergy_contraindications(
    tool_results: list[dict[str, Any]],
) -> list[VerificationFinding]:
    """Check if any mentioned medications conflict with known allergies."""
    findings: list[VerificationFinding] = []
    # TODO(safety): Implement allergy cross-reference against medications
    return findings


def verify_inline(state: dict[str, Any]) -> dict[str, Any]:
    """Run deterministic safety checks on tool results.

    Hard-block findings immediately route to synthesize with a safety
    alert instead of a triage response.
    """
    tool_results = state.get("tool_results", [])

    findings: list[VerificationFinding] = []
    findings.extend(_check_drug_interactions(tool_results))
    findings.extend(_check_allergy_contraindications(tool_results))

    has_hard_block = any(
        f.severity == VerificationSeverity.HARD_BLOCK for f in findings
    )

    result: dict[str, Any] = {
        "verification_findings": findings,
        "has_hard_block": has_hard_block,
    }

    if has_hard_block:
        messages = [f.message for f in findings if f.severity == VerificationSeverity.HARD_BLOCK]
        result["blocked"] = True
        result["block_reason"] = "Safety alert: " + "; ".join(messages)

    return result
