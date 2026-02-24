"""Tests for POST /api/feedback endpoint."""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from src.api.main import create_app


@pytest.fixture
def app():
    return create_app()


@pytest.fixture
async def client(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
async def test_submit_feedback_up(client: AsyncClient) -> None:
    """Valid thumbs-up feedback returns 200 with correct fields."""
    resp = await client.post(
        "/api/feedback",
        json={"message_id": "msg-123", "rating": "up"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["message_id"] == "msg-123"
    assert body["rating"] == "up"
    assert "id" in body
    assert "timestamp" in body


@pytest.mark.asyncio
async def test_submit_feedback_invalid_rating(client: AsyncClient) -> None:
    """Invalid rating value returns 422 validation error."""
    resp = await client.post(
        "/api/feedback",
        json={"message_id": "msg-456", "rating": "invalid"},
    )
    assert resp.status_code == 422
