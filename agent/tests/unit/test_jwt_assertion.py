"""Tests for JWT bearer assertion generation (SMART Backend Services)."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import jwt
import pytest

if TYPE_CHECKING:
    from pathlib import Path

from src.auth.jwt_assertion import (
    build_client_assertion,
    create_jwks,
    generate_rsa_keypair,
)

CLIENT_ID = "test-opentriage-client"
TOKEN_URL = "http://localhost:8300/oauth2/default/token"


@pytest.fixture
def rsa_keypair(tmp_path: Path) -> tuple[bytes, bytes]:
    """Generate a temporary RSA key pair for testing."""
    return generate_rsa_keypair(tmp_path / "keys")


class TestGenerateRsaKeypair:
    """Test RSA key pair generation."""

    def test_generates_key_files(self, tmp_path: Path) -> None:
        key_dir = tmp_path / "keys"
        private_pem, public_pem = generate_rsa_keypair(key_dir)

        assert (key_dir / "private.pem").exists()
        assert (key_dir / "public.pem").exists()
        assert private_pem == (key_dir / "private.pem").read_bytes()
        assert public_pem == (key_dir / "public.pem").read_bytes()

    def test_pem_format(self, tmp_path: Path) -> None:
        private_pem, public_pem = generate_rsa_keypair(tmp_path / "keys")

        assert private_pem.startswith(b"-----BEGIN PRIVATE KEY-----")
        assert public_pem.startswith(b"-----BEGIN PUBLIC KEY-----")

    def test_idempotent_directory_creation(self, tmp_path: Path) -> None:
        key_dir = tmp_path / "nested" / "keys"
        generate_rsa_keypair(key_dir)
        # Second call should not raise
        generate_rsa_keypair(key_dir)


class TestCreateJwks:
    """Test JWKS creation from public key."""

    def test_jwks_structure(self, rsa_keypair: tuple[bytes, bytes]) -> None:
        _, public_pem = rsa_keypair
        jwks = create_jwks(public_pem)

        assert "keys" in jwks
        assert len(jwks["keys"]) == 1

        key = jwks["keys"][0]
        assert key["kty"] == "RSA"
        assert key["alg"] == "RS384"
        assert key["use"] == "sig"
        assert "n" in key
        assert "e" in key

    def test_jwks_serializable(self, rsa_keypair: tuple[bytes, bytes]) -> None:
        _, public_pem = rsa_keypair
        jwks = create_jwks(public_pem)
        serialized = json.dumps(jwks)
        assert json.loads(serialized) == jwks


class TestBuildClientAssertion:
    """Test JWT client assertion building and signing."""

    def test_assertion_is_valid_jwt(self, rsa_keypair: tuple[bytes, bytes]) -> None:
        private_pem, public_pem = rsa_keypair
        token = build_client_assertion(private_pem, CLIENT_ID, TOKEN_URL)

        # Decode without verification to check structure
        decoded = jwt.decode(token, public_pem, algorithms=["RS384"], audience=TOKEN_URL)
        assert decoded["iss"] == CLIENT_ID
        assert decoded["sub"] == CLIENT_ID
        assert decoded["aud"] == TOKEN_URL

    def test_required_claims_present(self, rsa_keypair: tuple[bytes, bytes]) -> None:
        private_pem, public_pem = rsa_keypair
        token = build_client_assertion(private_pem, CLIENT_ID, TOKEN_URL)

        decoded = jwt.decode(token, public_pem, algorithms=["RS384"], audience=TOKEN_URL)
        required_claims = {"iss", "sub", "aud", "jti", "iat", "nbf", "exp"}
        assert required_claims.issubset(decoded.keys())

    def test_expiration_is_60_seconds(self, rsa_keypair: tuple[bytes, bytes]) -> None:
        private_pem, public_pem = rsa_keypair
        token = build_client_assertion(private_pem, CLIENT_ID, TOKEN_URL)

        decoded = jwt.decode(token, public_pem, algorithms=["RS384"], audience=TOKEN_URL)
        assert decoded["exp"] - decoded["iat"] == 60

    def test_jti_is_unique(self, rsa_keypair: tuple[bytes, bytes]) -> None:
        private_pem, public_pem = rsa_keypair
        token1 = build_client_assertion(private_pem, CLIENT_ID, TOKEN_URL)
        token2 = build_client_assertion(private_pem, CLIENT_ID, TOKEN_URL)

        decoded1 = jwt.decode(token1, public_pem, algorithms=["RS384"], audience=TOKEN_URL)
        decoded2 = jwt.decode(token2, public_pem, algorithms=["RS384"], audience=TOKEN_URL)
        assert decoded1["jti"] != decoded2["jti"]

    def test_rs384_signature(self, rsa_keypair: tuple[bytes, bytes]) -> None:
        private_pem, public_pem = rsa_keypair
        token = build_client_assertion(private_pem, CLIENT_ID, TOKEN_URL)

        header = jwt.get_unverified_header(token)
        assert header["alg"] == "RS384"

        # Verify with the matching public key succeeds
        jwt.decode(token, public_pem, algorithms=["RS384"], audience=TOKEN_URL)

    def test_wrong_key_rejects(self, tmp_path: Path) -> None:
        private_pem, _ = generate_rsa_keypair(tmp_path / "keys1")
        _, other_public = generate_rsa_keypair(tmp_path / "keys2")

        token = build_client_assertion(private_pem, CLIENT_ID, TOKEN_URL)

        with pytest.raises(jwt.InvalidSignatureError):
            jwt.decode(token, other_public, algorithms=["RS384"], audience=TOKEN_URL)
