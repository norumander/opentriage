"""Tests for the tool registry — configure, get, reset."""

from __future__ import annotations

import pytest

from tools.base import BaseTool
from tools.registry import configure_tools, get_tool, reset_registry


class TestToolRegistry:
    """Tool registry CRUD and dependency injection."""

    def setup_method(self) -> None:
        reset_registry()

    def teardown_method(self) -> None:
        reset_registry()

    def test_configure_creates_all_tools(self, mock_fhir_client) -> None:  # type: ignore[no-untyped-def]
        configure_tools(fhir_client=mock_fhir_client)
        for name in [
            "patient_summary",
            "medications",
            "vitals",
            "encounters",
            "providers",
            "appointments",
            "drug_interactions",
            "triage_urgency",
        ]:
            tool = get_tool(name)
            assert isinstance(tool, BaseTool)
            assert tool.name == name

    def test_get_tool_unknown_raises(self, mock_fhir_client) -> None:  # type: ignore[no-untyped-def]
        configure_tools(fhir_client=mock_fhir_client)
        with pytest.raises(KeyError, match="Unknown tool"):
            get_tool("nonexistent")

    def test_reset_clears_registry(self, mock_fhir_client) -> None:  # type: ignore[no-untyped-def]
        configure_tools(fhir_client=mock_fhir_client)
        assert get_tool("patient_summary") is not None
        reset_registry()
        # After reset, lazy init will create a default client
        # but the tools should be fresh instances
        tool = get_tool("patient_summary")
        assert tool is not None

    def test_configure_with_mock_client_injects(self, mock_fhir_client) -> None:  # type: ignore[no-untyped-def]
        configure_tools(fhir_client=mock_fhir_client)
        ps_tool = get_tool("patient_summary")
        # Verify the mock client was injected
        assert hasattr(ps_tool, "fhir_client")
        assert ps_tool.fhir_client is mock_fhir_client  # type: ignore[attr-defined]

    def test_lazy_init_on_first_get(self) -> None:
        """get_tool auto-configures if not yet configured."""
        reset_registry()
        tool = get_tool("patient_summary")
        assert isinstance(tool, BaseTool)

    def test_reconfigure_replaces_tools(self, mock_fhir_client) -> None:  # type: ignore[no-untyped-def]
        configure_tools(fhir_client=mock_fhir_client)
        first = get_tool("patient_summary")
        configure_tools(fhir_client=mock_fhir_client)
        second = get_tool("patient_summary")
        assert first is not second
