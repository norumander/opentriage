"""Deterministic (inline) verification checks — hard-block tier.

These checks run without LLM calls and produce immediate hard-block
findings for known dangerous situations.
"""

from __future__ import annotations

from typing import Any

from src.agent.state import VerificationFinding, VerificationSeverity

# Known major drug-drug interaction pairs (RxNorm codes)
# These are hard-coded as a safety net even when external APIs are down
KNOWN_MAJOR_INTERACTIONS: list[tuple[str, str, str]] = [
    ("11289", "1191", "Warfarin + Aspirin: increased bleeding risk"),
    ("11289", "4917", "Warfarin + Ibuprofen: increased bleeding risk"),
    ("32968", "4337", "MAOIs + SSRIs: serotonin syndrome risk"),
    ("6809", "4337", "Meperidine + SSRIs: serotonin syndrome risk"),
    ("36567", "82122", "Simvastatin + Gemfibrozil: rhabdomyolysis risk"),
]


def check_drug_interactions_safety(
    medications: list[dict[str, Any]],
) -> list[VerificationFinding]:
    """Check medication list against known major interaction pairs.

    Args:
        medications: List of medication dicts with 'rxnorm_code' field.

    Returns:
        List of VerificationFindings for any detected major interactions.
    """
    findings: list[VerificationFinding] = []
    rxcodes = {m.get("rxnorm_code", "") for m in medications if m.get("rxnorm_code")}

    for code_a, code_b, description in KNOWN_MAJOR_INTERACTIONS:
        if code_a in rxcodes and code_b in rxcodes:
            findings.append(
                VerificationFinding(
                    severity=VerificationSeverity.HARD_BLOCK,
                    check_name="known_major_interaction",
                    message=description,
                    details={"drug_a_rxcui": code_a, "drug_b_rxcui": code_b},
                    source="inline",
                )
            )

    return findings


def check_allergy_contraindications(
    medications: list[dict[str, Any]],
    allergies: list[dict[str, Any]],
) -> list[VerificationFinding]:
    """Check if any medications conflict with known allergies.

    Args:
        medications: List of medication dicts with 'name' field.
        allergies: List of allergy dicts with 'substance' field.

    Returns:
        List of VerificationFindings for any contraindications.
    """
    findings: list[VerificationFinding] = []
    allergy_substances = {a.get("substance", "").lower() for a in allergies}

    for med in medications:
        med_name = med.get("name", "").lower()
        for substance in allergy_substances:
            if substance and substance in med_name:
                findings.append(
                    VerificationFinding(
                        severity=VerificationSeverity.HARD_BLOCK,
                        check_name="allergy_contraindication",
                        message=f"Patient allergic to {substance}, prescribed {med.get('name', '')}",
                        details={"medication": med.get("name"), "allergen": substance},
                        source="inline",
                    )
                )

    return findings


def check_dosage_bounds(
    medications: list[dict[str, Any]],
) -> list[VerificationFinding]:
    """Check medication dosages against known safe ranges.

    Args:
        medications: List of medication dicts with dosage info.

    Returns:
        List of VerificationFindings for any out-of-bounds dosages.
    """
    findings: list[VerificationFinding] = []
    # TODO(safety): Implement dosage range database and checking logic
    return findings
