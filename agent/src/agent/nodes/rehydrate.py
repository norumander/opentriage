"""Rehydrate node — restore PHI tokens to original values.

Reads: phi_map, tool_results
Writes: tool_results (with PHI restored)
"""

from __future__ import annotations

import json
from typing import Any

from src.phi.tokenizer import rehydrate_phi


def rehydrate(state: dict[str, Any]) -> dict[str, Any]:
    """Replace HMAC tokens with original PHI values in tool results.

    This runs only after verification passes, immediately before
    synthesis. The synthesize node sees real patient data.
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
        # If rehydration breaks JSON structure, use original results
        restored_results = tool_results

    return {"tool_results": restored_results}
