"""LLM-as-judge verification — source attribution checking.

Deterministic check that clinical claims reference available data sources.
"""

from __future__ import annotations


def check_source_attribution(
    response_text: str,
    available_references: list[str],
) -> list[str]:
    """Check that the response includes a Data Sources section.

    The synthesis prompt instructs the LLM to describe data by clinical
    meaning rather than inlining raw FHIR resource IDs.  The programmatic
    ``citations`` array (populated from ``tool_results``) remains the
    authoritative source list for the UI.  This check verifies that the
    response contains a ``## Data Sources`` section.

    Returns list of issues found (empty when attribution is adequate).
    """
    unattributed: list[str] = []

    if not available_references:
        if len(response_text) > 100:
            unattributed.append(
                "Response contains clinical content but no source references available"
            )
        return unattributed

    # Check for a Data Sources section in the response
    if "## Data Sources" not in response_text and len(response_text) > 200:
        unattributed.append("Response does not include a Data Sources section")

    return unattributed
