"""Fixtures for live FHIR integration tests.

These tests require:
  - OpenEMR Docker instance running
  - FHIR client registered and enabled (bootstrap_fhir.py)
  - Test data seeded (SQL or seed script)
  - .env configured with FHIR_CLIENT_ID, FHIR_PRIVATE_KEY_PATH, TEST_PATIENT_ID
"""

from __future__ import annotations

import os
from typing import Any
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from dotenv import load_dotenv

from tools.fhir.client import FhirClient
from tools.registry import configure_tools, reset_registry

# Load .env for live tests (FHIR credentials, TEST_PATIENT_ID, etc.)
load_dotenv()


def _fhir_reachable() -> bool:
    """Check if the FHIR server is reachable."""
    base_url = os.getenv("FHIR_BASE_URL", "https://localhost:9300/apis/default/fhir")
    try:
        response = httpx.get(f"{base_url}/metadata", timeout=5.0, verify=False)
        return response.status_code == 200
    except (httpx.ConnectError, httpx.ConnectTimeout):
        return False


@pytest.fixture
def require_docker() -> None:
    """Skip test if FHIR server is not reachable."""
    if not _fhir_reachable():
        pytest.skip("OpenEMR Docker instance not running or not reachable")


@pytest.fixture
def live_fhir_client(require_docker: None) -> FhirClient:
    """Create a real FhirClient from environment variables."""
    return FhirClient()


@pytest.fixture
def live_patient_id() -> str:
    """Get the test patient ID from environment."""
    patient_id = os.getenv("TEST_PATIENT_ID", "")
    if not patient_id:
        pytest.skip("TEST_PATIENT_ID not set — run seed_test_data.py first")
    return patient_id


@pytest.fixture
def configure_live_tools(live_fhir_client: FhirClient) -> Any:
    """Configure tool registry with the live FHIR client."""
    configure_tools(fhir_client=live_fhir_client)
    yield
    reset_registry()


@pytest.fixture
def mock_llm() -> Any:
    """Mock the LLM for graph tests that don't need real LLM calls.

    Live FHIR tests verify data flow, not LLM quality.
    """
    mock_response = AsyncMock()
    mock_response.content = "Test triage response based on patient data."
    mock_chat = AsyncMock()
    mock_chat.ainvoke = AsyncMock(return_value=mock_response)

    with (
        patch("src.agent.nodes.classify.ChatAnthropic", return_value=mock_chat),
        patch("src.agent.nodes.synthesize.ChatAnthropic", return_value=mock_chat),
        patch("src.agent.nodes.verify_llm.ChatAnthropic", return_value=mock_chat),
    ):
        yield mock_chat
