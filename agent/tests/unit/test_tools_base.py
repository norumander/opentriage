"""Tests for BaseTool error handling and ToolInput/ToolOutput models."""

from __future__ import annotations

import pytest

from tools.base import BaseTool, ToolInput, ToolOutput


class MockSuccessTool(BaseTool):
    """Tool that always succeeds."""

    name = "mock_success"

    async def _execute(self, tool_input: ToolInput) -> ToolOutput:
        return ToolOutput(
            tool_name=self.name,
            success=True,
            data={"result": "ok"},
            source_references=[f"Patient/{tool_input.patient_id}"],
        )


class MockFailureTool(BaseTool):
    """Tool that always raises an exception."""

    name = "mock_failure"

    async def _execute(self, tool_input: ToolInput) -> ToolOutput:
        raise ValueError("Something went wrong in the tool")


class MockTimeoutTool(BaseTool):
    """Tool that raises a timeout error."""

    name = "mock_timeout"

    async def _execute(self, tool_input: ToolInput) -> ToolOutput:
        raise TimeoutError("FHIR server did not respond")


class TestToolInput:
    """Test ToolInput Pydantic model."""

    def test_valid_input(self) -> None:
        tool_input = ToolInput(patient_id="abc-123")
        assert tool_input.patient_id == "abc-123"

    def test_serialization(self) -> None:
        tool_input = ToolInput(patient_id="abc-123")
        data = tool_input.model_dump()
        assert data == {"patient_id": "abc-123"}


class TestToolOutput:
    """Test ToolOutput Pydantic model."""

    def test_success_output(self) -> None:
        output = ToolOutput(
            tool_name="test",
            success=True,
            data={"key": "value"},
            source_references=["Patient/123"],
        )
        assert output.success is True
        assert output.error is None

    def test_failure_output(self) -> None:
        output = ToolOutput(
            tool_name="test",
            success=False,
            error="Connection refused",
        )
        assert output.success is False
        assert output.error == "Connection refused"
        assert output.data == {}

    def test_default_source_references(self) -> None:
        output = ToolOutput(tool_name="test", success=True)
        assert output.source_references == []


class TestBaseToolExecute:
    """Test BaseTool.execute() error handling wrapper."""

    @pytest.mark.asyncio
    async def test_successful_execution(self) -> None:
        tool = MockSuccessTool()
        result = await tool.execute(ToolInput(patient_id="abc-123"))
        assert result.success is True
        assert result.data == {"result": "ok"}
        assert "Patient/abc-123" in result.source_references

    @pytest.mark.asyncio
    async def test_exception_returns_failure_output(self) -> None:
        tool = MockFailureTool()
        result = await tool.execute(ToolInput(patient_id="abc-123"))
        assert result.success is False
        assert result.error is not None
        assert "ValueError" in result.error
        assert "Something went wrong" in result.error

    @pytest.mark.asyncio
    async def test_timeout_returns_failure_output(self) -> None:
        tool = MockTimeoutTool()
        result = await tool.execute(ToolInput(patient_id="abc-123"))
        assert result.success is False
        assert result.error is not None
        assert "TimeoutError" in result.error

    @pytest.mark.asyncio
    async def test_tool_name_preserved_on_error(self) -> None:
        tool = MockFailureTool()
        result = await tool.execute(ToolInput(patient_id="abc-123"))
        assert result.tool_name == "mock_failure"
