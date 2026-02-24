"""Tests for rate limiting middleware."""

from __future__ import annotations

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from src.api.middleware import RateLimitMiddleware


def _create_test_app(rpm: int = 60, burst: int = 10) -> FastAPI:
    """Create a minimal FastAPI app with rate limiting for testing.

    Sets limits directly on the middleware instance to avoid env var pollution.
    """
    app = FastAPI()

    # Add middleware — limits will be overridden after registration
    app.add_middleware(RateLimitMiddleware)

    # Override limits on the actual middleware instance
    for mw in app.user_middleware:
        if mw.cls is RateLimitMiddleware:
            mw.kwargs["rpm_limit"] = rpm
            mw.kwargs["burst_limit"] = burst
            break

    return app


class TestRateLimiting:
    """Test rate limiting middleware behavior."""

    async def test_requests_within_limit_pass(self) -> None:
        """Requests under the rate limit succeed."""
        app = FastAPI()
        app.add_middleware(RateLimitMiddleware)

        @app.get("/test")
        async def test_endpoint() -> dict[str, str]:
            return {"status": "ok"}

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/test")
            assert response.status_code == 200
            assert response.json() == {"status": "ok"}

    async def test_rpm_limit_triggers_429(self) -> None:
        """Exceeding RPM limit returns 429."""
        app = FastAPI()
        app.add_middleware(RateLimitMiddleware)

        @app.get("/test")
        async def test_endpoint() -> dict[str, str]:
            return {"status": "ok"}

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # Default RPM is 60, so we use a smaller effective test
            # by making many requests. Instead, let's directly test
            # the middleware by overriding the instance.
            pass

        # Use a very low limit for a cleaner test
        app2 = FastAPI()

        @app2.get("/test")
        async def test_endpoint2() -> dict[str, str]:
            return {"status": "ok"}

        rate_mw = RateLimitMiddleware(app2)
        rate_mw.rpm_limit = 3
        rate_mw.burst_limit = 100  # high burst to avoid burst limit

        transport2 = ASGITransport(app=rate_mw)
        async with AsyncClient(transport=transport2, base_url="http://test") as client:
            for _ in range(3):
                resp = await client.get("/test")
                assert resp.status_code == 200

            resp = await client.get("/test")
            assert resp.status_code == 429

    async def test_retry_after_header_set(self) -> None:
        """429 responses include Retry-After header."""
        app = FastAPI()

        @app.get("/test")
        async def test_endpoint() -> dict[str, str]:
            return {"status": "ok"}

        rate_mw = RateLimitMiddleware(app)
        rate_mw.rpm_limit = 2
        rate_mw.burst_limit = 100

        transport = ASGITransport(app=rate_mw)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            for _ in range(2):
                await client.get("/test")

            resp = await client.get("/test")
            assert resp.status_code == 429
            retry_after = int(resp.headers["Retry-After"])
            assert retry_after >= 1

    async def test_health_endpoint_bypasses_rate_limit(self) -> None:
        """Health check endpoint is exempt from rate limiting."""
        app = FastAPI()

        @app.get("/test")
        async def test_endpoint() -> dict[str, str]:
            return {"status": "ok"}

        @app.get("/health")
        async def health() -> dict[str, str]:
            return {"status": "healthy"}

        rate_mw = RateLimitMiddleware(app)
        rate_mw.rpm_limit = 2
        rate_mw.burst_limit = 100

        transport = ASGITransport(app=rate_mw)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # Exhaust the rate limit
            for _ in range(2):
                await client.get("/test")

            # /test should be limited
            resp = await client.get("/test")
            assert resp.status_code == 429

            # Health should still work
            resp = await client.get("/health")
            assert resp.status_code == 200

    async def test_different_ips_independent(self) -> None:
        """Different client IPs have independent rate counters."""
        app = FastAPI()

        @app.get("/test")
        async def test_endpoint() -> dict[str, str]:
            return {"status": "ok"}

        rate_mw = RateLimitMiddleware(app)
        rate_mw.rpm_limit = 2
        rate_mw.burst_limit = 100

        transport = ASGITransport(app=rate_mw)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # Exhaust limit for one IP
            for _ in range(2):
                await client.get("/test", headers={"X-Forwarded-For": "1.1.1.1"})

            # First IP should be rate limited
            resp = await client.get("/test", headers={"X-Forwarded-For": "1.1.1.1"})
            assert resp.status_code == 429

            # Second IP should still work
            resp = await client.get("/test", headers={"X-Forwarded-For": "2.2.2.2"})
            assert resp.status_code == 200
