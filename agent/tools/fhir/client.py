"""Async FHIR HTTP client with OAuth2 token management.

Handles authentication, token refresh, and TLS configuration
for communicating with the OpenEMR FHIR R4 API.
"""

from __future__ import annotations

import logging
import os
import time
from typing import Any

import httpx

logger = logging.getLogger(__name__)


class FhirAuthError(Exception):
    """Raised when FHIR authentication fails."""


class FhirClient:
    """Async HTTP client for FHIR R4 API calls.

    Manages OAuth2 client credentials flow with automatic token refresh.
    """

    def __init__(
        self,
        base_url: str | None = None,
        client_id: str | None = None,
        client_secret: str | None = None,
        token_url: str | None = None,
        verify_tls: bool | None = None,
    ) -> None:
        self.base_url: str = base_url or os.getenv(
            "FHIR_BASE_URL", "http://localhost:8300/apis/default/fhir"
        ) or ""
        self.client_id: str = client_id or os.getenv("FHIR_CLIENT_ID", "") or ""
        self.client_secret: str = client_secret or os.getenv("FHIR_CLIENT_SECRET", "") or ""
        self.token_url: str = token_url or os.getenv(
            "FHIR_TOKEN_URL", "http://localhost:8300/oauth2/default/token"
        ) or ""
        verify_env = os.getenv("FHIR_VERIFY_TLS", "true")
        self.verify_tls = verify_tls if verify_tls is not None else (verify_env.lower() != "false")

        self._access_token: str = ""
        self._token_expires_at: float = 0.0

    async def _refresh_token(self, client: httpx.AsyncClient) -> None:
        """Obtain or refresh the OAuth2 access token."""
        response = await client.post(
            self.token_url,
            data={
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "scope": "openid fhirUser patient/*.read",
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )

        if response.status_code != 200:
            raise FhirAuthError(
                f"Token request failed ({response.status_code}): {response.text}"
            )

        token_data = response.json()
        self._access_token = token_data["access_token"]
        expires_in = token_data.get("expires_in", 3600)
        self._token_expires_at = time.time() + expires_in - 60  # refresh 60s early

    def _token_is_valid(self) -> bool:
        """Check if the current token is still valid."""
        return bool(self._access_token) and time.time() < self._token_expires_at

    async def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Make an authenticated GET request to the FHIR API."""
        async with httpx.AsyncClient(verify=self.verify_tls, timeout=30.0) as client:
            if not self._token_is_valid():
                await self._refresh_token(client)

            url = f"{self.base_url.rstrip('/')}/{path.lstrip('/')}"
            response = await client.get(
                url,
                params=params,
                headers={"Authorization": f"Bearer {self._access_token}"},
            )

            if response.status_code == 401:
                # Token might have expired, try one refresh
                await self._refresh_token(client)
                response = await client.get(
                    url,
                    params=params,
                    headers={"Authorization": f"Bearer {self._access_token}"},
                )

            response.raise_for_status()
            result: dict[str, Any] = response.json()
            return result
