"""Verify inline node — deterministic safety checks (hard-blocks).

Reads: tool_results, classification
Writes: verification_findings, has_hard_block, blocked, block_reason

Five layers of checking:
1. API results — check drug_interactions tool output for major interactions
2. Label warnings — check OpenFDA label text for serious contraindications
3. Hardcoded pairs — call ``check_drug_interactions_safety()`` as a safety net
4. Allergy conflicts — call ``check_allergy_contraindications()`` for cross-ref
5. Dosage bounds — call ``check_dosage_bounds()`` against curated max daily doses
"""

from __future__ import annotations

from typing import Any

from src.agent.state import VerificationFinding, VerificationSeverity
from src.verification.inline import (
    check_allergy_contraindications,
    check_dosage_bounds,
    check_drug_interactions_safety,
)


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
                    findings.append(
                        VerificationFinding(
                            severity=VerificationSeverity.HARD_BLOCK,
                            check_name="drug_interaction_major",
                            message=(
                                f"Major interaction between {interaction.get('drug_a', '?')} "
                                f"and {interaction.get('drug_b', '?')}: "
                                f"{interaction.get('description', 'Unknown')}"
                            ),
                            details=interaction,
                            source="inline",
                        )
                    )

    return findings


def _check_label_warnings(tool_results: list[dict[str, Any]]) -> list[VerificationFinding]:
    """Check OpenFDA label warnings for serious contraindications."""
    findings: list[VerificationFinding] = []

    for result in tool_results:
        if result.get("tool_name") != "drug_interactions":
            continue
        if not result.get("success"):
            continue

        for warning in result.get("data", {}).get("label_warnings", []):
            if warning.get("has_serious_keyword"):
                findings.append(
                    VerificationFinding(
                        severity=VerificationSeverity.HARD_BLOCK,
                        check_name="openfda_label_warning",
                        message=(
                            f"Serious label warning for {warning.get('drug', '?')}: "
                            f"{warning.get('text', '')[:200]}"
                        ),
                        details=warning,
                        source="inline",
                    )
                )

    return findings


def _extract_medications(tool_results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Extract medication list from the medications tool output."""
    for result in tool_results:
        if result.get("tool_name") == "medications" and result.get("success"):
            return list(result.get("data", {}).get("medications", []))
    return []


def _extract_allergies(tool_results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Extract allergy list from the patient_summary tool output."""
    for result in tool_results:
        if result.get("tool_name") == "patient_summary" and result.get("success"):
            return list(result.get("data", {}).get("allergies", []))
    return []


def verify_inline(state: dict[str, Any]) -> dict[str, Any]:
    """Run deterministic safety checks on tool results.

    Hard-block findings immediately route to synthesize with a safety
    alert instead of a triage response.
    """
    tool_results = state.get("tool_results", [])

    findings: list[VerificationFinding] = []

    # Layer 1: API results — drug interaction tool output
    findings.extend(_check_drug_interactions(tool_results))

    # Layer 2: OpenFDA label warnings — serious contraindications
    findings.extend(_check_label_warnings(tool_results))

    # Layer 3: Hardcoded safety net — known dangerous pairs
    medications = _extract_medications(tool_results)
    findings.extend(check_drug_interactions_safety(medications))

    # Layer 4: Allergy cross-reference
    allergies = _extract_allergies(tool_results)
    findings.extend(check_allergy_contraindications(medications, allergies))

    # Layer 5: Dosage range checking against curated max daily doses
    findings.extend(check_dosage_bounds(medications))

    has_hard_block = any(f.severity == VerificationSeverity.HARD_BLOCK for f in findings)

    result: dict[str, Any] = {
        "verification_findings": findings,
        "has_hard_block": has_hard_block,
    }

    if has_hard_block:
        messages = [f.message for f in findings if f.severity == VerificationSeverity.HARD_BLOCK]
        result["blocked"] = True
        result["block_reason"] = "Safety alert: " + "; ".join(messages)

    return result
