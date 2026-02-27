"""Eval-specific fixtures and configuration.

Eval tests require API keys and are marked with @pytest.mark.eval.
They run against live LLM endpoints and measure quality metrics.

The ``pytest_sessionfinish`` hook generates a timestamped report and
appends a summary line to ``docs/eval-history.jsonl``.
"""

from __future__ import annotations

import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock

import pytest

from src.eval.collector import get_results, reset
from src.eval.history import append_run
from src.eval.report import generate_eval_report, save_eval_json, save_eval_report
from src.eval.scorer import score_response
from tools.fhir.client import FhirClient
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

_AGENT_ROOT = Path(__file__).resolve().parent.parent.parent
_REPORTS_DIR = _AGENT_ROOT / "docs" / "eval-reports"
_HISTORY_PATH = _AGENT_ROOT / "docs" / "eval-history.jsonl"


@pytest.fixture(autouse=True)
def _reset_collector() -> None:
    """Reset the collector at the start of each eval session."""
    # This runs per-test but reset() is idempotent after first call.
    pass


def pytest_configure(config: Any) -> None:
    """Reset collector at the start of an eval session."""
    reset()


def pytest_sessionfinish(session: Any, exitstatus: int) -> None:
    """Generate report and append history after all eval tests finish."""
    results = get_results()
    if not results:
        return

    # Generate and save timestamped report
    report = generate_eval_report(results, history_path=_HISTORY_PATH)
    timestamp = datetime.now(tz=UTC).strftime("%Y%m%d-%H%M%S")
    report_path = _REPORTS_DIR / f"eval-{timestamp}.md"
    save_eval_report(report, report_path)

    # Save per-case JSON for dashboard consumption
    json_path = _REPORTS_DIR / f"eval-results-{timestamp}.json"
    save_eval_json(results, json_path)

    # Append summary to history JSONL
    append_run(results, _HISTORY_PATH)

    # Push to LangSmith (best-effort, requires LANGCHAIN_API_KEY)
    if os.getenv("LANGCHAIN_API_KEY"):
        try:
            from langsmith import Client

            from src.eval.langsmith_sync import ensure_dataset, push_experiment
            from tests.golden.test_golden_regression import load_golden_cases

            ls_client = Client()
            ds_name = os.getenv("LANGSMITH_DATASET", "opentriage-golden")
            ensure_dataset(ls_client, ds_name, load_golden_cases())
            url = push_experiment(ls_client, ds_name, results)
            print(f"\nLangSmith experiment: {url}")
        except Exception as exc:
            print(f"\nLangSmith sync failed (non-blocking): {exc}")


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
        if path == "Encounter" or path.startswith("Encounter"):
            return MOCK_ENCOUNTERS_BUNDLE
        if path == "Practitioner" or path.startswith("Practitioner"):
            return MOCK_PRACTITIONERS_BUNDLE
        if path == "Appointment" or path.startswith("Appointment"):
            return MOCK_APPOINTMENTS_BUNDLE
        return {"resourceType": "Bundle", "type": "searchset", "total": 0, "entry": []}

    client.get = AsyncMock(side_effect=mock_get)  # type: ignore[method-assign]
    return client


@pytest.fixture
def eval_scorer() -> Any:
    """Return the score_response function for eval tests."""
    return score_response
