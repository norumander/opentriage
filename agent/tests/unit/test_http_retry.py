"""Tests for HTTP retry logic."""

from __future__ import annotations

import httpx
import pytest
import respx

from src.agent.http_retry import http_get_with_retry


class TestHttpGetWithRetry:
    """Test HTTP GET retry behavior."""

    @pytest.mark.asyncio
    @respx.mock
    async def test_success_on_first_try(self) -> None:
        respx.get("https://example.com/data").respond(200, json={"ok": True})
        async with httpx.AsyncClient() as client:
            resp = await http_get_with_retry(client, "https://example.com/data")
        assert resp.status_code == 200

    @pytest.mark.asyncio
    @respx.mock
    async def test_retries_on_500(self) -> None:
        route = respx.get("https://example.com/data")
        route.side_effect = [
            httpx.Response(500, text="error"),
            httpx.Response(500, text="error"),
            httpx.Response(200, json={"ok": True}),
        ]
        async with httpx.AsyncClient() as client:
            resp = await http_get_with_retry(
                client,
                "https://example.com/data",
                base_delay=0.01,
            )
        assert resp.status_code == 200

    @pytest.mark.asyncio
    @respx.mock
    async def test_retries_on_429(self) -> None:
        route = respx.get("https://example.com/data")
        route.side_effect = [
            httpx.Response(429, text="rate limited"),
            httpx.Response(200, json={"ok": True}),
        ]
        async with httpx.AsyncClient() as client:
            resp = await http_get_with_retry(
                client,
                "https://example.com/data",
                base_delay=0.01,
            )
        assert resp.status_code == 200

    @pytest.mark.asyncio
    @respx.mock
    async def test_returns_error_after_max_retries(self) -> None:
        route = respx.get("https://example.com/data")
        route.side_effect = [
            httpx.Response(503, text="unavailable"),
            httpx.Response(503, text="unavailable"),
            httpx.Response(503, text="unavailable"),
            httpx.Response(503, text="unavailable"),
        ]
        async with httpx.AsyncClient() as client:
            resp = await http_get_with_retry(
                client,
                "https://example.com/data",
                base_delay=0.01,
            )
        # After exhausting retries, returns the last error response
        assert resp.status_code == 503

    @pytest.mark.asyncio
    async def test_retries_on_connection_error(self) -> None:
        call_count = 0

        async def side_effect(request: httpx.Request) -> httpx.Response:
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise httpx.ConnectError("Connection refused")
            return httpx.Response(200, json={"ok": True})

        transport = httpx.MockTransport(side_effect)
        async with httpx.AsyncClient(transport=transport) as client:
            resp = await http_get_with_retry(
                client,
                "https://example.com/data",
                base_delay=0.01,
            )
        assert resp.status_code == 200
        assert call_count == 3
