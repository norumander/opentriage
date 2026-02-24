"""JWT Bearer Assertion for SMART Backend Services (RFC 7523).

OpenEMR's client_credentials grant requires a signed JWT assertion
instead of a simple client_secret. This module generates RS384-signed
JWTs with the exact claims OpenEMR validates.

References:
  - OpenEMR: ClientCredentialsAssertionGenerator.php (lines 12-43)
  - OpenEMR: JWTClientAuthenticationService.php (lines 127-134, 251-269)
  - SMART Backend Services: https://hl7.org/fhir/smart-app-launch/backend-services.html
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pathlib import Path

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

logger = logging.getLogger(__name__)

_ALGORITHM = "RS384"
_KEY_SIZE = 4096
_ASSERTION_LIFETIME_SECONDS = 60


def generate_rsa_keypair(key_dir: Path) -> tuple[bytes, bytes]:
    """Generate an RSA 4096-bit key pair and write PEM files.

    Args:
        key_dir: Directory to write private.pem and public.pem into.
            Created if it doesn't exist.

    Returns:
        Tuple of (private_key_pem, public_key_pem) as bytes.
    """
    key_dir.mkdir(parents=True, exist_ok=True)

    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=_KEY_SIZE,
    )

    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )

    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    (key_dir / "private.pem").write_bytes(private_pem)
    (key_dir / "public.pem").write_bytes(public_pem)
    logger.info("RSA key pair written to %s", key_dir)

    return private_pem, public_pem


def create_jwks(public_key_pem: bytes) -> dict[str, Any]:
    """Create a JWKS (JSON Web Key Set) from an RSA public key.

    Args:
        public_key_pem: PEM-encoded RSA public key.

    Returns:
        JWKS dict suitable for OAuth2 dynamic client registration.
    """
    from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey

    public_key = serialization.load_pem_public_key(public_key_pem)
    if not isinstance(public_key, RSAPublicKey):
        raise TypeError("Expected RSA public key")

    numbers = public_key.public_numbers()

    # Convert integers to base64url-encoded bytes (no padding)
    import base64

    def _int_to_base64url(n: int, length: int) -> str:
        data = n.to_bytes(length, byteorder="big")
        return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")

    # RSA 4096 = 512 bytes for n, 3 bytes for e
    n_bytes = (numbers.n.bit_length() + 7) // 8
    e_bytes = (numbers.e.bit_length() + 7) // 8

    jwk: dict[str, str] = {
        "kty": "RSA",
        "alg": _ALGORITHM,
        "use": "sig",
        "n": _int_to_base64url(numbers.n, n_bytes),
        "e": _int_to_base64url(numbers.e, e_bytes),
    }

    return {"keys": [jwk]}


def build_client_assertion(
    private_key_pem: bytes,
    client_id: str,
    token_url: str,
) -> str:
    """Build a signed JWT client assertion for OAuth2 token request.

    OpenEMR requires these exact claims (from ClientCredentialsAssertionGenerator):
      - iss: client_id
      - sub: client_id
      - aud: token endpoint URL
      - jti: unique UUID (replay prevention)
      - iat: issued-at timestamp
      - nbf: not-before timestamp (= iat)
      - exp: expiration (iat + 60s)

    Args:
        private_key_pem: PEM-encoded RSA private key.
        client_id: OAuth2 client identifier.
        token_url: Token endpoint URL (used as audience).

    Returns:
        Signed JWT string.
    """
    now = int(time.time())

    payload: dict[str, Any] = {
        "iss": client_id,
        "sub": client_id,
        "aud": token_url,
        "jti": str(uuid.uuid4()),
        "iat": now,
        "nbf": now,
        "exp": now + _ASSERTION_LIFETIME_SECONDS,
    }

    return jwt.encode(payload, private_key_pem, algorithm=_ALGORITHM)


def load_jwks_from_key_dir(key_dir: Path) -> dict[str, Any]:
    """Load JWKS from a key directory containing public.pem.

    Args:
        key_dir: Directory containing public.pem.

    Returns:
        JWKS dict.

    Raises:
        FileNotFoundError: If public.pem doesn't exist.
    """
    public_pem = (key_dir / "public.pem").read_bytes()
    return create_jwks(public_pem)


def jwks_to_json(jwks: dict[str, Any]) -> str:
    """Serialize JWKS to a compact JSON string."""
    return json.dumps(jwks, separators=(",", ":"))
