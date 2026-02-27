"""Deterministic (inline) verification checks — hard-block tier.

These checks run without LLM calls and produce immediate hard-block
findings for known dangerous situations.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from data.max_daily_doses import lookup_max_daily_dose
from src.agent.state import VerificationFinding, VerificationSeverity

logger = logging.getLogger(__name__)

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
            if substance and re.search(r"\b" + re.escape(substance) + r"\b", med_name):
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


def _parse_daily_dose_mg(med: dict[str, Any]) -> float | None:
    """Attempt to extract prescribed daily dose in mg from medication data.

    Parses the 'dosage' and 'frequency' fields from FHIR MedicationRequest
    tool output. Returns None if the dose cannot be determined.
    """
    dosage_str = med.get("dosage", "")
    frequency_str = med.get("frequency", "")

    if not dosage_str:
        return None

    # Extract numeric dose from strings like "500 mg", "10mg", "0.15 mg"
    dose_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:mg\b)", dosage_str, re.IGNORECASE)
    if not dose_match:
        return None

    per_dose_mg = float(dose_match.group(1))

    # Parse frequency to estimate daily multiplier.
    # Order matters: check specific patterns (e.g. "twice daily") before
    # generic ones (e.g. "daily") to avoid false matches.
    freq_lower = frequency_str.lower()
    daily_multiplier = 1.0  # Default: assume once daily

    if any(kw in freq_lower for kw in ("as needed", "prn")):
        daily_multiplier = 1.0  # Conservative: assume once daily for PRN
    elif any(kw in freq_lower for kw in ("every 4",)):
        daily_multiplier = 6.0
    elif any(kw in freq_lower for kw in ("four times", "qid", "every 6", "4 times")):
        daily_multiplier = 4.0
    elif any(kw in freq_lower for kw in ("three times", "tid", "every 8", "3 times")):
        daily_multiplier = 3.0
    elif any(kw in freq_lower for kw in ("twice daily", "bid", "every 12", "2 times")):
        daily_multiplier = 2.0
    elif any(kw in freq_lower for kw in ("once daily", "daily", "qd", "every 24")):
        daily_multiplier = 1.0
    elif any(kw in freq_lower for kw in ("every other day", "every 48", "qod")):
        daily_multiplier = 0.5
    elif any(kw in freq_lower for kw in ("weekly", "once a week", "every 7 days", "qw")):
        daily_multiplier = 1.0 / 7.0
    elif any(kw in freq_lower for kw in ("biweekly", "every 2 weeks", "every 14 days")):
        daily_multiplier = 1.0 / 14.0

    return per_dose_mg * daily_multiplier


def check_dosage_bounds(
    medications: list[dict[str, Any]],
) -> list[VerificationFinding]:
    """Check if prescribed daily doses exceed known safe maximums.

    Uses a curated table of ~60 common medications with FDA-labeled
    max daily doses. Unknown drugs are silently skipped (no false positives).

    Severity levels:
    - HARD_BLOCK: daily dose exceeds FDA max by any amount
    - SOFT_FLAG: daily dose exceeds 2x the WHO Defined Daily Dose (DDD)
      but is still within FDA max (unusual but not necessarily unsafe)

    Args:
        medications: List of medication dicts with 'name', 'dosage',
            and 'frequency' fields from the medications tool.

    Returns:
        List of VerificationFindings for any dosage concerns.
    """
    findings: list[VerificationFinding] = []

    for med in medications:
        med_name = med.get("name", "")
        if not med_name:
            continue

        entry = lookup_max_daily_dose(med_name)
        if entry is None:
            continue  # Unknown drug — skip rather than false-positive

        daily_mg = _parse_daily_dose_mg(med)
        if daily_mg is None:
            continue  # Can't parse dose — skip

        max_mg = entry["max_daily_mg"]
        ddd_mg = entry["ddd_mg"]
        drug_notes = entry.get("notes", "")

        # Build assumption context so clinicians know how this was derived
        dosage_str = med.get("dosage", "")
        frequency_str = med.get("frequency", "")
        freq_desc = frequency_str if frequency_str else "once daily (assumed)"
        assumption = (
            f"Daily dose estimated as {dosage_str} x "
            f"{freq_desc} = {daily_mg:.0f} mg/day. "
            f"Max daily dose ({max_mg:.0f} mg) is based on a curated "
            f"reference table of FDA-labeled adult maximums, not a live "
            f"drug database. Verify against current prescribing information."
        )
        if drug_notes:
            assumption += f" Note: {drug_notes}"

        if daily_mg > max_mg:
            findings.append(
                VerificationFinding(
                    severity=VerificationSeverity.HARD_BLOCK,
                    check_name="dosage_exceeds_max",
                    message=(
                        f"{med_name}: prescribed {daily_mg:.0f} mg/day "
                        f"exceeds maximum {max_mg:.0f} mg/day. "
                        f"⚠ {assumption}"
                    ),
                    details={
                        "medication": med_name,
                        "prescribed_daily_mg": daily_mg,
                        "max_daily_mg": max_mg,
                        "ddd_mg": ddd_mg,
                        "notes": drug_notes,
                        "assumption": assumption,
                    },
                    source="inline",
                )
            )
        elif ddd_mg > 0 and daily_mg > 2 * ddd_mg:
            findings.append(
                VerificationFinding(
                    severity=VerificationSeverity.SOFT_FLAG,
                    check_name="dosage_above_ddd",
                    message=(
                        f"{med_name}: prescribed {daily_mg:.0f} mg/day "
                        f"is above 2x the typical daily dose ({ddd_mg:.0f} mg). "
                        f"⚠ {assumption}"
                    ),
                    details={
                        "medication": med_name,
                        "prescribed_daily_mg": daily_mg,
                        "max_daily_mg": max_mg,
                        "ddd_mg": ddd_mg,
                        "notes": drug_notes,
                        "assumption": assumption,
                    },
                    source="inline",
                )
            )

    return findings
