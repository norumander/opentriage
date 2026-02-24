"""Mock FHIR client that returns fixture data instead of calling a live server.

Activated by ``USE_MOCK_FHIR=true`` — used for public demos where no real
OpenEMR instance is available. Implements the same ``get()`` interface as
:class:`tools.fhir.client.FhirClient`.
"""

from __future__ import annotations

import logging
from typing import Any

from tools.mocks.fhir_responses import (
    MOCK_ALLERGIES_BUNDLE,
    MOCK_APPOINTMENTS_BUNDLE,
    MOCK_CONDITIONS_BUNDLE,
    MOCK_ENCOUNTERS_BUNDLE,
    MOCK_MEDICATIONS_BUNDLE,
    MOCK_PATIENT,
    MOCK_PRACTITIONERS_BUNDLE,
    MOCK_VITALS_BUNDLE,
)

logger = logging.getLogger(__name__)

# Map FHIR path prefixes to fixture data
_ROUTE_TABLE: list[tuple[str, dict[str, Any]]] = [
    ("Patient/", MOCK_PATIENT),
    ("Condition", MOCK_CONDITIONS_BUNDLE),
    ("AllergyIntolerance", MOCK_ALLERGIES_BUNDLE),
    ("MedicationRequest", MOCK_MEDICATIONS_BUNDLE),
    ("Observation", MOCK_VITALS_BUNDLE),
    ("Encounter", MOCK_ENCOUNTERS_BUNDLE),
    ("Practitioner", MOCK_PRACTITIONERS_BUNDLE),
    ("Appointment", MOCK_APPOINTMENTS_BUNDLE),
]


class MockFhirClient:
    """Drop-in replacement for FhirClient that returns fixture data."""

    async def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Route the request path to the matching fixture."""
        for prefix, fixture in _ROUTE_TABLE:
            if path.startswith(prefix):
                logger.debug("MockFhirClient: %s -> fixture", path)
                return fixture

        logger.warning("MockFhirClient: no fixture for path %r", path)
        return {"resourceType": "Bundle", "type": "searchset", "total": 0, "entry": []}

    async def post(
        self,
        path: str,
        json_data: dict[str, Any],
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """No-op for mock mode — POST is not used in triage flow."""
        logger.warning("MockFhirClient: POST to %r ignored in mock mode", path)
        return {"resourceType": "OperationOutcome", "issue": []}
