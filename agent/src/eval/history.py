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
