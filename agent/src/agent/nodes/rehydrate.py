"""Rehydrate node — restore PHI tokens to original values.

Reads: phi_map, tool_results
Writes: tool_results (with PHI restored)
"""

from __future__ import annotations

import json
import logging
from typing import Any

from src.phi.tokenizer import rehydrate_phi

logger = logging.getLogger(__name__)


def rehydrate(state: dict[str, Any]) -> dict[str, Any]:
    """Replace HMAC tokens with original PHI values in tool results.

    This runs only after verification passes, immediately before
    synthesis. The synthesize node sees real patient data.

    If rehydration produces invalid JSON, the node blocks the response
    rather than leaking PHI tokens into the synthesize output.
    """
    phi_map = state.get("phi_map", {})
    tool_results = state.get("tool_results", [])

    if not phi_map:
        return {"tool_results": tool_results}

    # Rehydrate PHI tokens in the serialized tool results
    serialized = json.dumps(tool_results, default=str)
    rehydrated = rehydrate_phi(serialized, phi_map)

    try:
        restored_results: list[dict[str, Any]] = json.loads(rehydrated)
    except json.JSONDecodeError:
        logger.error(
            "PHI rehydration produced invalid JSON — blocking response "
            "to prevent tokenized PHI from reaching the user."
        )
        return {
            "tool_results": [],
            "blocked": True,
            "block_reason": (
                "Internal error: PHI re-hydration failed. "
                "Please retry or consult a healthcare provider directly."
            ),
        }

    return {"tool_results": restored_results}
