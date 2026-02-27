"""Tool registry — central factory for tool instances.

Provides dependency injection of FhirClient into FHIR-backed tools,
and lazy initialization of all tools. Tests swap in mock clients via
``configure_tools(fhir_client=mock)``.
"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any

from tools.fhir.client import FhirClient

if TYPE_CHECKING:
    from tools.base import BaseTool

_registry: dict[str, BaseTool] = {}
_configured = False


def configure_tools(fhir_client: FhirClient | None = None, **kwargs: Any) -> None:
    """Initialize all tools with the given dependencies.

    Args:
        fhir_client: FhirClient instance (real or mock). If ``None``,
            a default ``FhirClient()`` is constructed from env vars.
        **kwargs: Reserved for future tool-specific configuration.
    """
    global _configured
    if fhir_client is not None:
        client = fhir_client
    elif os.getenv("USE_MOCK_FHIR", "false").lower() == "true":
        from tools.mocks.fhir_mock_client import MockFhirClient

        client = MockFhirClient()  # type: ignore[assignment]
    else:
        client = FhirClient()

    # Import here to avoid circular imports at module load
    from tools.external.drug_interactions import DrugInteractionTool
    from tools.external.triage_urgency import TriageUrgencyTool
    from tools.fhir.appointments import AppointmentsTool
    from tools.fhir.encounters import EncountersTool
    from tools.fhir.medications import MedicationsTool
    from tools.fhir.patient_summary import PatientSummaryTool
    from tools.fhir.providers import ProvidersTool
    from tools.fhir.vitals import VitalsTool

    _registry.clear()
    _registry["patient_summary"] = PatientSummaryTool(fhir_client=client)
    _registry["medications"] = MedicationsTool(fhir_client=client)
    _registry["vitals"] = VitalsTool(fhir_client=client)
    _registry["encounters"] = EncountersTool(fhir_client=client)
    _registry["providers"] = ProvidersTool(fhir_client=client)
    _registry["appointments"] = AppointmentsTool(fhir_client=client)
    _registry["drug_interactions"] = DrugInteractionTool()
    _registry["triage_urgency"] = TriageUrgencyTool()
    _configured = True


def get_tool(name: str) -> BaseTool:
    """Return a tool by name, lazy-initializing on first call.

    Raises:
        KeyError: If the tool name is not recognized.
    """
    if not _configured:
        configure_tools()
    if name not in _registry:
        raise KeyError(f"Unknown tool: {name!r}")
    return _registry[name]


def get_fhir_client() -> FhirClient | None:
    """Return the FHIR client used by registered tools, if any.

    Used for lifecycle management (e.g., closing connection pool on shutdown).
    """
    tool = _registry.get("patient_summary")
    if tool is not None and hasattr(tool, "fhir_client"):
        return tool.fhir_client  # type: ignore[no-any-return]
    return None


def reset_registry() -> None:
    """Clear the registry. Used in tests to reset state between runs."""
    global _configured
    _registry.clear()
    _configured = False
