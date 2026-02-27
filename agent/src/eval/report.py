"""Evaluation report generation.

Produces timestamped markdown reports with per-case scores, latency
and cost summaries, and historical trend data.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pathlib import Path

from src.eval.history import compute_tool_accuracy, detect_regression, load_history


def generate_eval_report(
    results: list[dict[str, Any]],
    history_path: Path | None = None,
    golden_cases: list[dict[str, Any]] | None = None,
) -> str:
    """Generate a markdown evaluation report.

    Args:
        results: List of dicts with keys: case_name, clinical, safety,
                 attribution, completeness, clarity, composite.
                 Optional: total_latency_ms, cost_usd, node_timings.
        history_path: Path to eval-history.jsonl for trend section.
        golden_cases: Golden case dicts for tool accuracy computation.

    Returns:
        Markdown-formatted report string.
    """
    now = datetime.now(tz=UTC)
    lines: list[str] = []
    lines.append(f"# Eval Report — {now.strftime('%Y-%m-%d %H:%M UTC')}\n")

    # --- Per-case scoring table ---
    lines.append("## Scored Results\n")
    lines.append("| Case | Clin | Safe | Attr | Comp | Clar | Score | Latency | Cost |")
    lines.append("|------|------|------|------|------|------|-------|---------|------|")

    composites: list[float] = []
    scorer_failures = 0
    for r in results:
        name = r.get("case_name", "unknown")
        clinical = r.get("clinical", 0)
        safety = r.get("safety", 0)
        attribution = r.get("attribution", 0)
        completeness = r.get("completeness", 0)
        clarity = r.get("clarity", 0)
        composite = r.get("composite", 0)
        latency = r.get("total_latency_ms")
        cost = r.get("cost_usd")
        failed = r.get("scorer_failed", False)
        composites.append(float(composite))

        if failed:
            scorer_failures += 1

        lat_str = f"{latency:.0f}ms" if latency is not None else "—"
        cost_str = f"${cost:.4f}" if cost is not None else "—"
        score_str = "**FAILED**" if failed else f"**{composite}**"

        lines.append(
            f"| {name} | {clinical} | {safety} | {attribution} "
            f"| {completeness} | {clarity} | {score_str} "
            f"| {lat_str} | {cost_str} |"
        )

    # --- Aggregate metrics ---
    if composites:
        sorted_c = sorted(composites)
        n = len(sorted_c)
        mean = sum(sorted_c) / n
        minimum = sorted_c[0]
        p25 = sorted_c[max(0, n // 4 - 1)]
        p50 = sorted_c[n // 2]
        pass_rate = sum(1 for c in sorted_c if c >= 3.5) / n * 100

        lines.append("")
        lines.append("## Aggregate Metrics\n")
        lines.append(f"- **Mean composite:** {mean:.2f}")
        lines.append(f"- **Min composite:** {minimum:.2f}")
        lines.append(f"- **P25:** {p25:.2f}")
        lines.append(f"- **P50:** {p50:.2f}")
        lines.append(f"- **Pass rate (>= 3.5):** {pass_rate:.0f}%")
        lines.append(f"- **Total cases:** {n}")
        if scorer_failures:
            lines.append(f"- **Scorer failures:** {scorer_failures} (scores are 0.0 for these)")

    # --- Latency summary ---
    latencies = [r["total_latency_ms"] for r in results if "total_latency_ms" in r]
    if latencies:
        sorted_l = sorted(latencies)
        nl = len(sorted_l)
        lines.append("")
        lines.append("## Latency Summary\n")
        lines.append(f"- **P50 latency:** {sorted_l[nl // 2]:.0f} ms")
        lines.append(f"- **P95 latency:** {sorted_l[int(nl * 0.95)]:.0f} ms")
        lines.append(f"- **Max latency:** {sorted_l[-1]:.0f} ms")

    # --- Cost summary ---
    costs = [r["cost_usd"] for r in results if "cost_usd" in r]
    if costs:
        lines.append("")
        lines.append("## Cost Summary\n")
        lines.append(f"- **Mean cost/query:** ${sum(costs) / len(costs):.4f}")
        lines.append(f"- **Max cost/query:** ${max(costs):.4f}")
        lines.append(f"- **Total run cost:** ${sum(costs):.4f}")

    # --- Tool accuracy ---
    if golden_cases:
        tool_acc = compute_tool_accuracy(results, golden_cases)
        lines.append("")
        lines.append("## Tool Selection Accuracy\n")
        lines.append(f"- **Precision:** {tool_acc['precision']:.1%}")
        lines.append(f"- **Recall:** {tool_acc['recall']:.1%}")
        lines.append(f"- **F1:** {tool_acc['f1']:.1%}")

    # --- Hallucination rate ---
    hallucination_count = sum(1 for r in results if r.get("hallucinations_found", 0) > 0)
    if results:
        hallucination_rate = hallucination_count / len(results)
        lines.append("")
        lines.append("## Hallucination Rate\n")
        lines.append(f"- **Cases with hallucinations:** {hallucination_count}/{len(results)}")
        lines.append(f"- **Rate:** {hallucination_rate:.1%}")

    # --- Historical trend ---
    if history_path is not None:
        history = load_history(history_path)
        if len(history) >= 2:
            lines.append("")
            lines.append("## Historical Trend (last 10 runs)\n")
            lines.append("| Date | Cases | Mean | P50 | Pass Rate |")
            lines.append("|------|-------|------|-----|-----------|")
            for entry in history[-10:]:
                ts = entry.get("timestamp", "?")[:10]
                nc = entry.get("num_cases", 0)
                mc = entry.get("mean_composite", 0)
                p = entry.get("p50_composite", 0)
                pr = entry.get("pass_rate", 0)
                lines.append(f"| {ts} | {nc} | {mc:.2f} | {p:.2f} | {pr:.0%} |")

            # Regression detection
            regressions = detect_regression(history[-1], history[-2])
            if regressions:
                lines.append("")
                lines.append("## Regressions Detected\n")
                for msg in regressions:
                    lines.append(f"- {msg}")

    lines.append("")
    return "\n".join(lines)


def save_eval_report(report: str, path: Path) -> None:
    """Write evaluation report to a markdown file.

    Args:
        report: Markdown report content.
        path: File path to write to (overwrites).
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        f.write(report)


def save_eval_json(results: list[dict[str, Any]], path: Path) -> None:
    """Write per-case eval results as JSON for dashboard consumption.

    Args:
        results: List of per-case score dicts.
        path: File path to write to (overwrites).
    """
    import json

    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(results, f, indent=2, default=str)
