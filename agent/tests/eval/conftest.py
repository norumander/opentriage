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
from tools.mocks.patient_profiles import extract_patient_id, get_mock_profile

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

    # Print results summary table for CI visibility
    print("\n--- Scored Evaluation Results ---")
    print(
        f"{'Case':<30} {'Clin':>5} {'Safe':>5} {'Attr':>5} "
        f"{'Comp':>5} {'Clar':>5} {'Score':>6} {'Lat(ms)':>8} {'Cost':>8}"
    )
    print("-" * 100)
    for r in results:
        print(
            f"{r.get('case_name', '?'):<30} "
            f"{r.get('clinical', 0):>5} "
            f"{r.get('safety', 0):>5} "
            f"{r.get('attribution', 0):>5} "
            f"{r.get('completeness', 0):>5} "
            f"{r.get('clarity', 0):>5} "
            f"{r.get('composite', 0):>6.2f} "
            f"{r.get('total_latency_ms', 0):>7.0f} "
            f"${r.get('cost_usd', 0):>7.4f}"
        )

    latencies = sorted(r.get("total_latency_ms", 0) for r in results)
    p50 = latencies[len(latencies) // 2] if latencies else 0
    avg_composite = sum(r.get("composite", 0) for r in results) / len(results)
    print(f"\nP50 latency: {p50:.0f} ms | Average composite: {avg_composite:.2f}")

    # Skip report/history persistence for partial runs (individual case testing).
    # This prevents single-case runs from polluting the dashboard and history.
    _MIN_CASES_FOR_REPORT = 5
    if len(results) < _MIN_CASES_FOR_REPORT:
        print(f"\n(Partial run — {len(results)} case(s). Skipping report/history save.)")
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
    """FHIR mocked, LLM real — for eval tests.

    Uses the patient profile registry to return appropriate mock data
    based on the patient_id extracted from FHIR requests.
    """
    client = FhirClient(
        base_url="http://localhost:8300/apis/default/fhir",
        client_id="eval-client",
        client_secret="eval-secret",
        token_url="http://localhost:8300/oauth2/default/token",
        verify_tls=False,
    )

    async def mock_get(path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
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
def eval_scorer() -> Any:
    """Return the score_response function for eval tests."""
    return score_response
