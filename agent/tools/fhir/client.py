"""Async FHIR HTTP client with OAuth2 token management.

Handles authentication via either JWT bearer assertion (SMART Backend
Services) or simple client_secret flow. Manages token refresh and TLS
configuration for communicating with the OpenEMR FHIR R4 API.
"""

from __future__ import annotations

import asyncio
import logging
import os
import time
from pathlib import Path
from typing import Any

import httpx

logger = logging.getLogger(__name__)

# Scopes for SMART Backend Services (client_credentials = system user context)
# OpenEMR requires system/ prefix for client_credentials grant
SMART_SCOPES = (
    "openid "
    "system/Patient.read system/Condition.read system/AllergyIntolerance.read "
    "system/MedicationRequest.read system/Observation.read "
    "system/Encounter.read system/Practitioner.read system/Appointment.read"
)


class FhirAuthError(Exception):
    """Raised when FHIR authentication fails."""


class FhirClient:
    """Async HTTP client for FHIR R4 API calls.

    Supports two auth modes:
      1. JWT bearer assertion (SMART Backend Services) — when private_key_path set
      2. Simple client_secret POST — legacy fallback for other FHIR servers
    """

    def __init__(
        self,
        base_url: str | None = None,
        client_id: str | None = None,
        client_secret: str | None = None,
        token_url: str | None = None,
        verify_tls: bool | None = None,
        private_key_path: str | None = None,
        scopes: str | None = None,
    ) -> None:
        self.base_url: str = (
            base_url or os.getenv("FHIR_BASE_URL", "https://localhost:9300/apis/default/fhir") or ""
        )
        if self.base_url.startswith("http://") and os.getenv("APP_ENV") != "development":
            logger.warning("FHIR_BASE_URL uses HTTP — use HTTPS in production")
        self.client_id: str = client_id or os.getenv("FHIR_CLIENT_ID", "") or ""
        self.client_secret: str = client_secret or os.getenv("FHIR_CLIENT_SECRET", "") or ""
        self.token_url: str = (
            token_url
            or os.getenv("FHIR_TOKEN_URL", "https://localhost:9300/oauth2/default/token")
            or ""
        )
        verify_env = os.getenv("FHIR_VERIFY_TLS", "true")
        self.verify_tls = verify_tls if verify_tls is not None else (verify_env.lower() != "false")

        key_path = (
            private_key_path
            if private_key_path is not None
            else os.getenv("FHIR_PRIVATE_KEY_PATH", "")
        )
        self._private_key_pem: bytes | None = None
        if key_path:
            path = Path(key_path)
            if path.exists():
                self._private_key_pem = path.read_bytes()
                logger.info("JWT auth enabled (key: %s)", key_path)
            else:
                logger.warning("FHIR_PRIVATE_KEY_PATH set but file not found: %s", key_path)

        self._scopes = scopes or SMART_SCOPES
        self._access_token: str = ""
        self._token_expires_at: float = 0.0
        self._token_lock: asyncio.Lock | None = None
        self._http_client: httpx.AsyncClient | None = None

    @property
    def uses_jwt_auth(self) -> bool:
        """Whether this client uses JWT bearer assertion auth."""
        return self._private_key_pem is not None

    def _get_token_lock(self) -> asyncio.Lock:
        """Lazily create the token refresh lock (must be in async context)."""
        if self._token_lock is None:
            self._token_lock = asyncio.Lock()
        return self._token_lock

    def _get_client(self) -> httpx.AsyncClient:
        """Get or create the persistent HTTP client with connection pooling."""
        if self._http_client is None or self._http_client.is_closed:
            self._http_client = httpx.AsyncClient(
                verify=self.verify_tls,
                timeout=30.0,
                limits=httpx.Limits(
                    max_connections=10,
                    max_keepalive_connections=5,
                ),
            )
        return self._http_client

    async def aclose(self) -> None:
        """Close the persistent HTTP client. Call during app shutdown."""
        if self._http_client is not None and not self._http_client.is_closed:
            await self._http_client.aclose()
            self._http_client = None

    async def _refresh_token(self, client: httpx.AsyncClient) -> None:
        """Obtain or refresh the OAuth2 access token (serialized)."""
        async with self._get_token_lock():
            # Double-check after acquiring lock — another coroutine may have refreshed
            if self._token_is_valid():
                return
            if self._private_key_pem is not None:
                await self._refresh_token_jwt(client)
            else:
                await self._refresh_token_simple(client)

    async def _refresh_token_jwt(self, client: httpx.AsyncClient) -> None:
        """JWT bearer assertion flow (SMART Backend Services)."""
        from src.auth.jwt_assertion import build_client_assertion

        assertion = build_client_assertion(
            private_key_pem=self._private_key_pem,  # type: ignore[arg-type]
            client_id=self.client_id,
            token_url=self.token_url,
        )

        response = await client.post(
            self.token_url,
            data={
                "grant_type": "client_credentials",
                "client_assertion_type": "urn:ietf:params:oauth:client-assertion-type:jwt-bearer",
                "client_assertion": assertion,
                "scope": self._scopes,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )

        if response.status_code != 200:
            raise FhirAuthError(
                f"JWT token request failed ({response.status_code}): {response.text}"
            )

        self._store_token(response.json())

    async def _refresh_token_simple(self, client: httpx.AsyncClient) -> None:
        """Simple client_secret flow (legacy/non-OpenEMR servers)."""
        response = await client.post(
            self.token_url,
            data={
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "scope": self._scopes,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )

        if response.status_code != 200:
            raise FhirAuthError(f"Token request failed ({response.status_code}): {response.text}")

        self._store_token(response.json())

    def _store_token(self, token_data: dict[str, Any]) -> None:
        """Store access token and compute expiry.

        Raises:
            FhirAuthError: If the token response is missing ``access_token``.
        """
        if "access_token" not in token_data:
            error_desc = token_data.get("error_description", token_data.get("error", "unknown"))
            raise FhirAuthError(f"OAuth2 token response missing access_token: {error_desc}")
        self._access_token = token_data["access_token"]
        expires_in = token_data.get("expires_in", 3600)
        self._token_expires_at = time.time() + expires_in - 60  # refresh 60s early

    def _token_is_valid(self) -> bool:
        """Check if the current token is still valid."""
        return bool(self._access_token) and time.time() < self._token_expires_at

    async def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Make an authenticated GET request to the FHIR API."""
        client = self._get_client()
        if not self._token_is_valid():
            await self._refresh_token(client)

        url = f"{self.base_url.rstrip('/')}/{path.lstrip('/')}"
        response = await client.get(
            url,
            params=params,
            headers={"Authorization": f"Bearer {self._access_token}"},
        )

        if response.status_code == 401:
            await self._refresh_token(client)
            response = await client.get(
                url,
                params=params,
                headers={"Authorization": f"Bearer {self._access_token}"},
            )

        response.raise_for_status()
        result: dict[str, Any] = response.json()
        return result

    async def post(
        self,
        path: str,
        json_data: dict[str, Any],
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Make an authenticated POST request to the FHIR API.

        Used by seed scripts to create FHIR resources (Patient, Condition, etc.).
        """
        client = self._get_client()
        if not self._token_is_valid():
            await self._refresh_token(client)

        url = f"{self.base_url.rstrip('/')}/{path.lstrip('/')}"
        response = await client.post(
            url,
            json=json_data,
            params=params,
            headers={
                "Authorization": f"Bearer {self._access_token}",
                "Content-Type": "application/fhir+json",
            },
        )

        if response.status_code == 401:
            await self._refresh_token(client)
            response = await client.post(
                url,
                json=json_data,
                params=params,
                headers={
                    "Authorization": f"Bearer {self._access_token}",
                    "Content-Type": "application/fhir+json",
                },
            )

        response.raise_for_status()
        result: dict[str, Any] = response.json()
        return result
