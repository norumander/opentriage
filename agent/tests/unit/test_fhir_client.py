"""Tests for FhirClient OAuth2 token management and HTTP methods."""

from __future__ import annotations

from typing import TYPE_CHECKING

import httpx
import pytest
import respx

if TYPE_CHECKING:
    from pathlib import Path

from src.auth.jwt_assertion import generate_rsa_keypair
from tools.fhir.client import FhirAuthError, FhirClient

BASE_URL = "http://localhost:8300/apis/default/fhir"
TOKEN_URL = "http://localhost:8300/oauth2/default/token"
TOKEN_RESPONSE = {
    "access_token": "mock-access-token-123",
    "token_type": "Bearer",
    "expires_in": 3600,
    "scope": "openid fhirUser system/Patient.rs",
}
PATIENT_RESPONSE = {"resourceType": "Patient", "id": "test-uuid"}


class TestFhirClientJwtAuth:
    """Test JWT bearer assertion auth flow."""

    @pytest.fixture
    def private_key_path(self, tmp_path: Path) -> str:
        key_dir = tmp_path / "keys"
        generate_rsa_keypair(key_dir)
        return str(key_dir / "private.pem")

    @respx.mock
    @pytest.mark.anyio
    async def test_jwt_auth_sends_assertion(self, private_key_path: str) -> None:
        """JWT auth sends client_assertion_type and client_assertion."""
        token_route = respx.post(TOKEN_URL).mock(
            return_value=httpx.Response(200, json=TOKEN_RESPONSE)
        )
        respx.get(f"{BASE_URL}/Patient/test-uuid").mock(
            return_value=httpx.Response(200, json=PATIENT_RESPONSE)
        )

        client = FhirClient(
            base_url=BASE_URL,
            client_id="test-client",
            token_url=TOKEN_URL,
            verify_tls=False,
            private_key_path=private_key_path,
        )

        await client.get("Patient/test-uuid")

        assert token_route.called
        request = token_route.calls[0].request
        body = request.content.decode()
        assert "client_assertion_type=urn" in body
        assert "client_assertion=" in body
        assert "client_secret" not in body

    @respx.mock
    @pytest.mark.anyio
    async def test_jwt_auth_token_stored(self, private_key_path: str) -> None:
        """After JWT auth, access token is stored and reused."""
        respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=TOKEN_RESPONSE))
        respx.get(f"{BASE_URL}/Patient/test-uuid").mock(
            return_value=httpx.Response(200, json=PATIENT_RESPONSE)
        )

        client = FhirClient(
            base_url=BASE_URL,
            client_id="test-client",
            token_url=TOKEN_URL,
            verify_tls=False,
            private_key_path=private_key_path,
        )

        await client.get("Patient/test-uuid")
        assert client._access_token == "mock-access-token-123"

    def test_uses_jwt_auth_property(self, private_key_path: str) -> None:
        client = FhirClient(
            base_url=BASE_URL,
            client_id="test-client",
            token_url=TOKEN_URL,
            private_key_path=private_key_path,
        )
        assert client.uses_jwt_auth is True

    def test_no_jwt_without_key(self) -> None:
        client = FhirClient(
            base_url=BASE_URL,
            client_id="test-client",
            client_secret="secret",
            token_url=TOKEN_URL,
            private_key_path="",
        )
        assert client.uses_jwt_auth is False


class TestFhirClientSimpleAuth:
    """Test simple client_secret auth flow (legacy fallback)."""

    @respx.mock
    @pytest.mark.anyio
    async def test_simple_auth_sends_secret(self) -> None:
        """Simple auth sends client_id and client_secret."""
        token_route = respx.post(TOKEN_URL).mock(
            return_value=httpx.Response(200, json=TOKEN_RESPONSE)
        )
        respx.get(f"{BASE_URL}/Patient/test-uuid").mock(
            return_value=httpx.Response(200, json=PATIENT_RESPONSE)
        )

        client = FhirClient(
            base_url=BASE_URL,
            client_id="test-client",
            client_secret="test-secret",
            token_url=TOKEN_URL,
            verify_tls=False,
            private_key_path="",
        )

        await client.get("Patient/test-uuid")

        assert token_route.called
        request = token_route.calls[0].request
        body = request.content.decode()
        assert "client_id=test-client" in body
        assert "client_secret=test-secret" in body

    @respx.mock
    @pytest.mark.anyio
    async def test_auth_failure_raises(self) -> None:
        respx.post(TOKEN_URL).mock(
            return_value=httpx.Response(401, json={"error": "invalid_client"})
        )

        client = FhirClient(
            base_url=BASE_URL,
            client_id="bad-client",
            client_secret="bad-secret",
            token_url=TOKEN_URL,
            verify_tls=False,
            private_key_path="",
        )

        with pytest.raises(FhirAuthError, match="401"):
            await client.get("Patient/test-uuid")


class TestFhirClientTokenRefresh:
    """Test automatic token refresh on 401."""

    @respx.mock
    @pytest.mark.anyio
    async def test_refreshes_on_401(self) -> None:
        """Client refreshes token when server returns 401."""
        respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=TOKEN_RESPONSE))

        call_count = 0

        def patient_handler(request: httpx.Request) -> httpx.Response:
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return httpx.Response(401, json={"error": "token_expired"})
            return httpx.Response(200, json=PATIENT_RESPONSE)

        respx.get(f"{BASE_URL}/Patient/test-uuid").mock(side_effect=patient_handler)

        client = FhirClient(
            base_url=BASE_URL,
            client_id="test-client",
            client_secret="test-secret",
            token_url=TOKEN_URL,
            verify_tls=False,
            private_key_path="",
        )
        # Pre-set an expired token so initial request goes through
        client._access_token = "expired-token"
        client._token_expires_at = float("inf")

        result = await client.get("Patient/test-uuid")
        assert result["resourceType"] == "Patient"
        assert call_count == 2  # first 401 + retry


class TestFhirClientPost:
    """Test POST method for FHIR resource creation."""

    @respx.mock
    @pytest.mark.anyio
    async def test_post_creates_resource(self) -> None:
        respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=TOKEN_RESPONSE))

        created_patient = {"resourceType": "Patient", "id": "new-uuid"}
        respx.post(f"{BASE_URL}/Patient").mock(
            return_value=httpx.Response(201, json=created_patient)
        )

        client = FhirClient(
            base_url=BASE_URL,
            client_id="test-client",
            client_secret="test-secret",
            token_url=TOKEN_URL,
            verify_tls=False,
            private_key_path="",
        )

        result = await client.post(
            "Patient", {"resourceType": "Patient", "name": [{"family": "Test"}]}
        )
        assert result["id"] == "new-uuid"

    @respx.mock
    @pytest.mark.anyio
    async def test_post_sends_fhir_content_type(self) -> None:
        respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=TOKEN_RESPONSE))
        post_route = respx.post(f"{BASE_URL}/Patient").mock(
            return_value=httpx.Response(201, json={"resourceType": "Patient", "id": "x"})
        )

        client = FhirClient(
            base_url=BASE_URL,
            client_id="test-client",
            client_secret="test-secret",
            token_url=TOKEN_URL,
            verify_tls=False,
            private_key_path="",
        )

        await client.post("Patient", {"resourceType": "Patient"})
        request = post_route.calls[0].request
        assert "application/fhir+json" in request.headers["content-type"]
