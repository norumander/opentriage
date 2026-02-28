"""Shared test fixtures for the OpenTriage test suite.

Provides mock FHIR clients, sample agent states, and test data
that avoid any real API calls or database connections.
"""

from __future__ import annotations

import os
from typing import Any
from unittest.mock import AsyncMock

import pytest

# Ensure PHI tokenization secret is always set for tests.
# Without this, the new RuntimeError guard in _get_secret() would
# cause any test touching tokenize_phi to fail.
os.environ.setdefault("PHI_TOKENIZATION_SECRET", "test-secret-for-unit-tests")

from src.agent.state import AgentState, QueryClassification
from tools.fhir.client import FhirClient
from tools.mocks.patient_profiles import extract_patient_id, get_mock_profile

SAMPLE_PATIENT_ID = "946da617-1234-5678-9abc-def012345678"


@pytest.fixture
def sample_patient_id() -> str:
    """Standard test patient UUID."""
    return SAMPLE_PATIENT_ID


@pytest.fixture
def mock_fhir_client() -> FhirClient:
    """FhirClient with mocked HTTP responses.

    Uses the patient profile registry to return appropriate mock data
    based on the patient_id extracted from FHIR requests.
    """
    client = FhirClient(
        base_url="http://localhost:8300/apis/default/fhir",
        client_id="test-client",
        client_secret="test-secret",
        token_url="http://localhost:8300/oauth2/default/token",
        verify_tls=False,
    )

    async def mock_get(path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Route mock FHIR responses based on resource type and patient profile."""
        patient_id = extract_patient_id(path, params)
        profile = get_mock_profile(patient_id)

        if path.startswith("Patient/"):
            return profile["patient"]
        if path == "Condition" or path.startswith("Condition"):
            return profile["conditions"]
        if path == "AllergyIntolerance" or path.startswith("AllergyIntolerance"):
            return profile["allergies"]
        if path == "MedicationRequest" or path.startswith("MedicationRequest"):
            return profile["medications"]
        if path == "Observation" or path.startswith("Observation"):
            return profile["vitals"]
        if path == "Encounter" or path.startswith("Encounter"):
            return profile["encounters"]
        if path == "Practitioner" or path.startswith("Practitioner"):
            return profile["practitioners"]
        if path == "Appointment" or path.startswith("Appointment"):
            return profile["appointments"]
        return {"resourceType": "Bundle", "type": "searchset", "total": 0, "entry": []}

    client.get = AsyncMock(side_effect=mock_get)  # type: ignore[method-assign]
    return client


@pytest.fixture
def sample_agent_state() -> AgentState:
    """A sample AgentState for testing graph nodes."""
    return AgentState(
        query="Patient Jane TestPatient reports chest pain and shortness of breath",
        patient_id=SAMPLE_PATIENT_ID,
        classification=QueryClassification.SYMPTOM,
    )  # type: ignore[typeddict-item]


@pytest.fixture
def sample_medications() -> list[dict[str, Any]]:
    """Sample medication list extracted from FHIR responses."""
    return [
        {
            "name": "Metformin 500mg",
            "rxnorm_code": "860975",
            "dosage": "500mg twice daily",
            "status": "active",
            "fhir_id": "c1a9d4e6-8b72-4f35-a9c1-5d6e7f8a9b0c",
        },
        {
            "name": "Lisinopril 10mg",
            "rxnorm_code": "314076",
            "dosage": "10mg once daily",
            "status": "active",
            "fhir_id": "d2b8e5f7-9c83-4046-b0d2-6e7f8a9b0c1d",
        },
    ]


@pytest.fixture
def sample_allergies() -> list[dict[str, Any]]:
    """Sample allergy list extracted from FHIR responses."""
    return [
        {
            "substance": "Penicillin",
            "reaction": "Anaphylaxis",
            "severity": "high",
            "status": "active",
            "fhir_id": "b7d2e9f1-4a83-4c56-9d12-3e4f5a6b7c8d",
        },
    ]
