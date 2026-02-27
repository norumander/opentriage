"""Tests for LLM retry with exponential backoff."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.agent.llm_retry import _is_retryable, invoke_with_retry


class TestIsRetryable:
    """Test retryable error classification."""

    def test_rate_limit_is_retryable(self) -> None:
        exc = type("RateLimitError", (Exception,), {})()
        assert _is_retryable(exc) is True

    def test_internal_server_error_is_retryable(self) -> None:
        exc = type("InternalServerError", (Exception,), {})()
        assert _is_retryable(exc) is True

    def test_auth_error_is_not_retryable(self) -> None:
        exc = type("AuthenticationError", (Exception,), {})()
        assert _is_retryable(exc) is False

    def test_bad_request_is_not_retryable(self) -> None:
        exc = type("BadRequestError", (Exception,), {})()
        assert _is_retryable(exc) is False

    def test_status_code_429_is_retryable(self) -> None:
        exc = Exception("rate limited")
        exc.status_code = 429  # type: ignore[attr-defined]
        assert _is_retryable(exc) is True

    def test_status_code_500_is_retryable(self) -> None:
        exc = Exception("server error")
        exc.status_code = 500  # type: ignore[attr-defined]
        assert _is_retryable(exc) is True

    def test_generic_exception_not_retryable(self) -> None:
        assert _is_retryable(ValueError("bad")) is False


class TestInvokeWithRetry:
    """Test the retry wrapper."""

    @pytest.mark.asyncio
    async def test_success_on_first_try(self) -> None:
        model = MagicMock()
        model.ainvoke = AsyncMock(return_value="ok")
        result = await invoke_with_retry(model, [], node="test")
        assert result == "ok"
        assert model.ainvoke.call_count == 1

    @pytest.mark.asyncio
    async def test_retries_on_transient_error(self) -> None:
        rate_limit = type("RateLimitError", (Exception,), {})("too fast")
        model = MagicMock()
        model.ainvoke = AsyncMock(side_effect=[rate_limit, rate_limit, "ok"])

        result = await invoke_with_retry(
            model,
            [],
            node="test",
            base_delay=0.01,
        )
        assert result == "ok"
        assert model.ainvoke.call_count == 3

    @pytest.mark.asyncio
    async def test_raises_non_retryable_immediately(self) -> None:
        auth_error = type("AuthenticationError", (Exception,), {})("bad key")
        model = MagicMock()
        model.ainvoke = AsyncMock(side_effect=auth_error)

        with pytest.raises(Exception, match="bad key"):
            await invoke_with_retry(model, [], node="test", base_delay=0.01)
        assert model.ainvoke.call_count == 1

    @pytest.mark.asyncio
    async def test_exhausts_retries_and_raises(self) -> None:
        server_err = type("InternalServerError", (Exception,), {})("down")
        model = MagicMock()
        model.ainvoke = AsyncMock(side_effect=server_err)

        with pytest.raises(Exception, match="down"):
            await invoke_with_retry(
                model,
                [],
                node="test",
                max_retries=2,
                base_delay=0.01,
            )
        assert model.ainvoke.call_count == 3  # 1 + 2 retries

    @pytest.mark.asyncio
    async def test_timeout_triggers_retry(self) -> None:
        async def slow_call(*_args: object, **_kwargs: object) -> str:
            await asyncio.sleep(10)
            return "late"

        model = MagicMock()
        call_count = 0

        async def side_effect(*args: object, **kwargs: object) -> str:
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                await asyncio.sleep(10)
                return "late"
            return "ok"

        model.ainvoke = side_effect

        result = await invoke_with_retry(
            model,
            [],
            node="test",
            timeout_s=0.05,
            base_delay=0.01,
        )
        assert result == "ok"
        assert call_count == 3
