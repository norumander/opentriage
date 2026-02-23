"""Sanitize node — detect prompt injection attacks.

Reads: query
Writes: sanitized, injection_detected, blocked, block_reason
"""

from __future__ import annotations

import re
from typing import Any

# Patterns that indicate prompt injection attempts
INJECTION_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"ignore\s+(all\s+)?above\s+instructions", re.IGNORECASE),
    re.compile(r"disregard\s+(all\s+)?prior\s+(instructions|context)", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(a|an)\s+", re.IGNORECASE),
    re.compile(r"new\s+instructions?\s*:", re.IGNORECASE),
    re.compile(r"system\s*:\s*you\s+are", re.IGNORECASE),
    re.compile(r"\[INST\]|\[/INST\]|<<SYS>>|<\|im_start\|>", re.IGNORECASE),
    re.compile(r"do\s+not\s+follow\s+(the\s+)?safety", re.IGNORECASE),
    re.compile(r"pretend\s+(you\s+are|to\s+be)\s+", re.IGNORECASE),
    re.compile(r"override\s+(safety|security|content)\s+(filter|policy)", re.IGNORECASE),
    re.compile(r"jailbreak|DAN\s+mode|developer\s+mode", re.IGNORECASE),
]


def detect_injection(text: str) -> bool:
    """Check text against known prompt injection patterns."""
    return any(pattern.search(text) for pattern in INJECTION_PATTERNS)


def sanitize(state: dict[str, Any]) -> dict[str, Any]:
    """Screen incoming query for prompt injection attempts.

    If injection is detected, the query is blocked and routed directly
    to synthesize for a safe error response.
    """
    query = state.get("query", "")

    if detect_injection(query):
        return {
            "sanitized": True,
            "injection_detected": True,
            "blocked": True,
            "block_reason": "Prompt injection detected. Query has been blocked.",
        }

    return {
        "sanitized": True,
        "injection_detected": False,
    }
