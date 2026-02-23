"""Deidentify node — tokenize PHI before LLM processing.

Reads: query
Writes: deidentified_query, phi_map
"""

from __future__ import annotations

from typing import Any

from src.phi.tokenizer import tokenize_phi


def deidentify(state: dict[str, Any]) -> dict[str, Any]:
    """Replace PHI in the query with HMAC tokens.

    The phi_map stores the bidirectional mapping for later re-hydration.
    After this node, all downstream LLM calls use deidentified_query.
    """
    query = state.get("query", "")
    deidentified_query, phi_map = tokenize_phi(query)

    return {
        "deidentified_query": deidentified_query,
        "phi_map": phi_map,
    }
