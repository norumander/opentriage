"""Health check endpoint with dependency validation.

Checks ANTHROPIC_API_KEY presence and optionally FHIR /metadata
reachability.
"""

from __future__ import annotations

import logging
import os
from typing import Any

logger = logging.getLogger(__name__)


async def check_health() -> dict[str, Any]:
    """Run health checks and return status report.

    Returns:
        Dict with overall status and per-check details.
    """
    checks: dict[str, str] = {}
    healthy = True

    # Check ANTHROPIC_API_KEY
    if os.getenv("ANTHROPIC_API_KEY"):
        checks["anthropic_api_key"] = "configured"
    else:
        checks["anthropic_api_key"] = "missing"
        healthy = False

    # Check FHIR reachability (non-blocking, optional)
    fhir_url = os.getenv("FHIR_BASE_URL", "")
    if fhir_url:
        try:
            import httpx

            async with httpx.AsyncClient(verify=False, timeout=5.0) as client:
                resp = await client.get(f"{fhir_url.rstrip('/')}/metadata")
                if resp.status_code == 200:
                    checks["fhir"] = "reachable"
                else:
                    checks["fhir"] = f"status {resp.status_code}"
        except Exception as exc:
            checks["fhir"] = f"unreachable: {type(exc).__name__}"
    else:
        checks["fhir"] = "not configured"

    return {
        "status": "healthy" if healthy else "degraded",
        "service": "opentriage",
        "checks": checks,
    }
