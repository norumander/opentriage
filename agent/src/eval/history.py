"""Eval history tracking — append-only JSONL for trend analysis.

Each eval run appends a single JSON line with summary metrics.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pathlib import Path


def append_run(
    results: list[dict[str, Any]],
    history_path: Path,
) -> dict[str, Any]:
    """Compute summary from results and append to JSONL file.

    Args:
        results: List of per-case score dicts.
        history_path: Path to the JSONL file (created if missing).

    Returns:
        The summary dict that was written.
    """
    composites = [float(r.get("composite", 0)) for r in results]
    n = len(composites)
    sorted_c = sorted(composites)

    summary: dict[str, Any] = {
        "timestamp": datetime.now(tz=UTC).isoformat(),
        "num_cases": n,
        "mean_composite": round(sum(sorted_c) / n, 3) if n else 0,
        "min_composite": sorted_c[0] if n else 0,
        "p50_composite": sorted_c[n // 2] if n else 0,
        "pass_rate": round(sum(1 for c in sorted_c if c >= 3.5) / n, 3) if n else 0,
    }

    # Include latency summary if present
    latencies = [r["total_latency_ms"] for r in results if "total_latency_ms" in r]
    if latencies:
        sorted_l = sorted(latencies)
        summary["p50_latency_ms"] = round(sorted_l[len(sorted_l) // 2], 1)
        summary["max_latency_ms"] = round(sorted_l[-1], 1)

    # Include cost summary if present
    costs = [r["cost_usd"] for r in results if "cost_usd" in r]
    if costs:
        summary["mean_cost_usd"] = round(sum(costs) / len(costs), 6)

    history_path.parent.mkdir(parents=True, exist_ok=True)
    with open(history_path, "a") as f:
        f.write(json.dumps(summary) + "\n")

    return summary


def load_history(history_path: Path) -> list[dict[str, Any]]:
    """Read all summary lines from the JSONL file.

    Returns an empty list if the file doesn't exist.
    """
    if not history_path.exists():
        return []

    entries: list[dict[str, Any]] = []
    with open(history_path) as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(json.loads(line))
    return entries


def detect_regression(
    current: dict[str, Any],
    previous: dict[str, Any],
) -> list[str]:
    """Compare current run summary to previous and flag regressions.

    Args:
        current: Current run summary dict.
        previous: Previous run summary dict.

    Returns:
        List of regression messages (empty if no regressions).
    """
    regressions: list[str] = []

    cur_mean = current.get("mean_composite", 0)
    prev_mean = previous.get("mean_composite", 0)
    if cur_mean < prev_mean - 0.1:
        regressions.append(
            f"Mean composite dropped: {prev_mean:.2f} -> {cur_mean:.2f}"
        )

    cur_pass = current.get("pass_rate", 0)
    prev_pass = previous.get("pass_rate", 0)
    if cur_pass < prev_pass - 0.05:
        regressions.append(
            f"Pass rate dropped: {prev_pass:.1%} -> {cur_pass:.1%}"
        )

    cur_p50 = current.get("p50_composite", 0)
    prev_p50 = previous.get("p50_composite", 0)
    if cur_p50 < prev_p50 - 0.2:
        regressions.append(
            f"P50 composite dropped: {prev_p50:.2f} -> {cur_p50:.2f}"
        )

    cur_tool_acc = current.get("tool_accuracy", 0)
    prev_tool_acc = previous.get("tool_accuracy", 0)
    if prev_tool_acc > 0 and cur_tool_acc < prev_tool_acc - 0.05:
        regressions.append(
            f"Tool accuracy dropped: {prev_tool_acc:.1%} -> {cur_tool_acc:.1%}"
        )

    return regressions


def compute_tool_accuracy(
    results: list[dict[str, Any]],
    golden_cases: list[dict[str, Any]],
) -> dict[str, float]:
    """Compute tool selection precision and recall across cases.

    Args:
        results: Eval results with 'case_name' and 'tools_called'.
        golden_cases: Golden cases with 'name' and 'expected_tools_called'.

    Returns:
        Dict with precision, recall, and f1 scores.
    """
    case_map = {c.get("name", ""): c for c in golden_cases}
    total_precision = 0.0
    total_recall = 0.0
    count = 0

    for r in results:
        case_name = r.get("case_name", "")
        golden = case_map.get(case_name)
        if golden is None:
            continue

        expected = set(golden.get("expected_tools_called", []))
        actual = set(r.get("tools_called", []))

        if not expected:
            continue

        count += 1
        if actual:
            precision = len(expected & actual) / len(actual)
            total_precision += precision
        recall = len(expected & actual) / len(expected)
        total_recall += recall

    if count == 0:
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0}

    avg_precision = total_precision / count
    avg_recall = total_recall / count
    f1 = (
        2 * avg_precision * avg_recall / (avg_precision + avg_recall)
        if (avg_precision + avg_recall) > 0
        else 0.0
    )

    return {
        "precision": round(avg_precision, 3),
        "recall": round(avg_recall, 3),
        "f1": round(f1, 3),
    }
