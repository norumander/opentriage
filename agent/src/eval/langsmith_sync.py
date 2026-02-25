"""LangSmith dataset sync and experiment push for eval results.

Uploads golden cases as a LangSmith Dataset (create-once, idempotent)
and pushes eval run results as an Experiment with per-case scores.

All functions are best-effort — failures are caught and logged,
never blocking the pytest session.
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from langsmith import Client

logger = logging.getLogger(__name__)

_DEFAULT_PATIENT_ID = "946da617-1234-5678-9abc-def012345678"


def ensure_dataset(
    client: Client,
    dataset_name: str,
    golden_cases: list[dict[str, Any]],
) -> Any:
    """Create or return the LangSmith dataset for golden cases.

    Idempotent: if a dataset with ``dataset_name`` already exists it is
    returned unchanged.  Otherwise a new dataset is created and populated
    with one example per golden case.
    """
    try:
        return client.read_dataset(dataset_name=dataset_name)
    except Exception:
        pass  # Dataset doesn't exist yet — create below

    dataset = client.create_dataset(
        dataset_name=dataset_name,
        description="OpenTriage golden eval cases",
    )

    inputs = []
    outputs = []
    metadata_list = []
    for case in golden_cases:
        inputs.append(
            {
                "query": case["query"],
                "patient_id": case.get("patient_id", _DEFAULT_PATIENT_ID),
            }
        )
        outputs.append(
            {
                "expected_classification": case.get("expected_classification"),
                "required_response_elements": case.get("required_response_elements", []),
            }
        )
        metadata_list.append(
            {
                "category": case.get("expected_classification"),
                "tags": case.get("tags", []),
                "name": case.get("name"),
            }
        )

    client.create_examples(
        inputs=inputs,
        outputs=outputs,
        metadata=metadata_list,
        dataset_id=dataset.id,
    )
    logger.info("Created LangSmith dataset '%s' with %d examples", dataset_name, len(golden_cases))
    return dataset


def push_experiment(
    client: Client,
    dataset_name: str,
    results: list[dict[str, Any]],
) -> str | None:
    """Push eval results as a LangSmith experiment.

    Creates a project (experiment) linked to the dataset, then records
    one run per result with per-dimension feedback scores.

    Returns the experiment URL on success, or ``None`` on failure.
    """
    dataset = client.read_dataset(dataset_name=dataset_name)
    timestamp = datetime.now(tz=UTC).strftime("%Y%m%d-%H%M%S")
    project_name = f"eval-{timestamp}"

    project = client.create_project(
        project_name=project_name,
        reference_dataset_id=dataset.id,
    )

    dimension_keys = ["clinical", "safety", "attribution", "completeness", "clarity"]

    for result in results:
        run_id = uuid.uuid4()
        start = datetime.now(tz=UTC)
        latency_ms = result.get("total_latency_ms", 0)
        end = start + timedelta(milliseconds=latency_ms)
        client.create_run(
            name=result.get("case_name", "eval-case"),
            run_type="chain",
            inputs={"query": result.get("query", "")},
            outputs={"response": result.get("response", "")},
            project_name=project_name,
            start_time=start,
            end_time=end,
            id=run_id,
        )

        # Composite score
        if "composite" in result:
            client.create_feedback(
                run_id=run_id,
                key="composite",
                score=float(result["composite"]),
            )

        # Per-dimension scores
        for dim in dimension_keys:
            if dim in result:
                client.create_feedback(
                    run_id=run_id,
                    key=dim,
                    score=float(result[dim]),
                )

        # Latency and cost as feedback
        if "total_latency_ms" in result:
            client.create_feedback(
                run_id=run_id,
                key="latency_ms",
                value=result["total_latency_ms"],
            )
        if "cost_usd" in result:
            client.create_feedback(
                run_id=run_id,
                key="cost_usd",
                value=result["cost_usd"],
            )

    # Use the SDK-provided URL which includes the correct org ID
    url = getattr(project, "url", None) or f"https://smith.langchain.com/projects/p/{project.id}"
    logger.info("Pushed %d results to LangSmith experiment: %s", len(results), url)
    return url
