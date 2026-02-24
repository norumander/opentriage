"""Eval-specific fixtures and configuration.

Eval tests require API keys and are marked with @pytest.mark.eval.
They run against live LLM endpoints and measure quality metrics.
"""

from __future__ import annotations

import os
from typing import Any
from unittest.mock import AsyncMock

import pytest

from src.eval.scorer import score_response
from tools.fhir.client import FhirClient
from tools.mocks.fhir_responses import (
    MOCK_ALLERGIES_BUNDLE,
    MOCK_CONDITIONS_BUNDLE,
    MOCK_MEDICATIONS_BUNDLE,
    MOCK_PATIENT,
    MOCK_VITALS_BUNDLE,
)


@pytest.fixture
def require_api_key() -> None:
    """Skip test if ANTHROPIC_API_KEY is not set."""
    if not os.getenv("ANTHROPIC_API_KEY"):
        pytest.skip("ANTHROPIC_API_KEY not set — skipping eval test")


@pytest.fixture
def eval_model_name() -> str:
    """Model to use for eval tests."""
    return os.getenv("TRIAGE_MODEL", "claude-sonnet-4-20250514")


@pytest.fixture
def mock_fhir_for_eval() -> FhirClient:
    """FHIR mocked, LLM real — for eval tests."""
    client = FhirClient(
        base_url="http://localhost:8300/apis/default/fhir",
        client_id="eval-client",
        client_secret="eval-secret",
        token_url="http://localhost:8300/oauth2/default/token",
        verify_tls=False,
    )

    async def mock_get(path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        if path.startswith("Patient/"):
            return MOCK_PATIENT
        if path == "Condition" or path.startswith("Condition"):
            return MOCK_CONDITIONS_BUNDLE
        if path == "AllergyIntolerance" or path.startswith("AllergyIntolerance"):
            return MOCK_ALLERGIES_BUNDLE
        if path == "MedicationRequest" or path.startswith("MedicationRequest"):
            return MOCK_MEDICATIONS_BUNDLE
        if path == "Observation" or path.startswith("Observation"):
            return MOCK_VITALS_BUNDLE
        return {"resourceType": "Bundle", "type": "searchset", "total": 0, "entry": []}

    client.get = AsyncMock(side_effect=mock_get)  # type: ignore[method-assign]
    return client


@pytest.fixture
def eval_scorer() -> Any:
    """Return the score_response function for eval tests."""
    return score_response
