"""PHI tokenization — HMAC-based replacement of protected health information.

PHI is detected via regex patterns, replaced with deterministic tokens
(HMAC-SHA256), and stored in a bidirectional map for later re-hydration.

Usage:
    deidentified, phi_map = tokenize_phi("John Smith, DOB 1985-03-15")
    # deidentified: "[PHI:a3f8c2d1], DOB [PHI:b7d1e4f5]"
    # phi_map: {"[PHI:a3f8c2d1]": "John Smith", "[PHI:b7d1e4f5]": "1985-03-15"}

    original = rehydrate_phi(deidentified, phi_map)
    # original: "John Smith, DOB 1985-03-15"
"""

from __future__ import annotations

import hashlib
import hmac
import os

from src.phi.patterns import find_all_phi


def _get_secret() -> bytes:
    """Get the HMAC secret from environment.

    Raises:
        RuntimeError: If PHI_TOKENIZATION_SECRET is not set. A hardcoded
            fallback would make PHI tokenization reversible by anyone.
    """
    secret = os.getenv("PHI_TOKENIZATION_SECRET")
    if not secret:
        raise RuntimeError(
            "PHI_TOKENIZATION_SECRET environment variable is required but not set. "
            "Generate one with: python -c \"import secrets; print(secrets.token_hex(32))\""
        )
    return secret.encode("utf-8")


def _generate_token(value: str, secret: bytes) -> str:
    """Generate a deterministic HMAC token for a PHI value.

    Same value + same secret = same token (deterministic for round-trip).
    Token is truncated to 8 hex chars for readability.
    """
    mac = hmac.new(secret, value.encode("utf-8"), hashlib.sha256)
    return f"[PHI:{mac.hexdigest()[:8]}]"


def tokenize_phi(text: str) -> tuple[str, dict[str, str]]:
    """Detect and replace PHI in text with HMAC tokens.

    Args:
        text: Input text potentially containing PHI.

    Returns:
        Tuple of (deidentified text, token-to-original mapping).
    """
    secret = _get_secret()
    phi_matches = find_all_phi(text)
    phi_map: dict[str, str] = {}

    # Sort by position (longest first to avoid partial replacements)
    phi_matches.sort(key=lambda m: (-len(m), text.find(m)))

    result = text
    for phi_value in phi_matches:
        token = _generate_token(phi_value, secret)
        phi_map[token] = phi_value
        result = result.replace(phi_value, token)

    return result, phi_map


def rehydrate_phi(text: str, phi_map: dict[str, str]) -> str:
    """Replace HMAC tokens with original PHI values.

    Args:
        text: Text containing [PHI:...] tokens.
        phi_map: Mapping from tokens to original values.

    Returns:
        Text with PHI restored.
    """
    result = text
    for token, original in phi_map.items():
        result = result.replace(token, original)
    return result
