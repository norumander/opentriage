"""LLM-as-judge verification — source attribution checking.

Deterministic check that clinical claims reference available data sources.
"""

from __future__ import annotations


def check_source_attribution(
    response_text: str,
    available_references: list[str],
) -> list[str]:
    """Check that clinical claims reference available data sources.

    Returns list of claims that lack source attribution.
    """
    unattributed: list[str] = []

    if not available_references:
        if len(response_text) > 100:
            unattributed.append(
                "Response contains clinical content but no source references available"
            )
        return unattributed

    # Check if any FHIR references are mentioned in the response
    refs_mentioned = sum(1 for ref in available_references if ref in response_text)
    if refs_mentioned == 0 and len(response_text) > 200:
        unattributed.append("Response does not reference any of the available FHIR resources")

    return unattributed
