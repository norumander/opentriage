"""Evaluation report generation.

Produces markdown tables summarizing per-case scores and aggregate
metrics from scored evaluation runs.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pathlib import Path


def generate_eval_report(results: list[dict[str, Any]]) -> str:
    """Generate a markdown evaluation report.

    Args:
        results: List of dicts with keys: case_name, clinical, safety,
                 attribution, completeness, clarity, composite.

    Returns:
        Markdown-formatted report string.
    """
    lines: list[str] = []
    lines.append("## Scored Evaluation Results\n")

    # Per-case table
    lines.append("| Case | Clinical | Safety | Attribution | Completeness | Clarity | Composite |")
    lines.append("|------|----------|--------|-------------|--------------|---------|-----------|")

    composites: list[float] = []
    for r in results:
        name = r.get("case_name", "unknown")
        clinical = r.get("clinical", 0)
        safety = r.get("safety", 0)
        attribution = r.get("attribution", 0)
        completeness = r.get("completeness", 0)
        clarity = r.get("clarity", 0)
        composite = r.get("composite", 0)
        composites.append(float(composite))

        lines.append(
            f"| {name} | {clinical} | {safety} | {attribution} "
            f"| {completeness} | {clarity} | **{composite}** |"
        )

    # Aggregate metrics
    if composites:
        sorted_c = sorted(composites)
        n = len(sorted_c)
        mean = sum(sorted_c) / n
        minimum = sorted_c[0]
        p25 = sorted_c[max(0, n // 4 - 1)]
        p50 = sorted_c[n // 2]
        pass_rate = sum(1 for c in sorted_c if c >= 3.5) / n * 100

        lines.append("")
        lines.append("### Aggregate Metrics\n")
        lines.append(f"- **Mean composite:** {mean:.2f}")
        lines.append(f"- **Min composite:** {minimum:.2f}")
        lines.append(f"- **P25:** {p25:.2f}")
        lines.append(f"- **P50:** {p50:.2f}")
        lines.append(f"- **Pass rate (>= 3.5):** {pass_rate:.0f}%")
        lines.append(f"- **Total cases:** {n}")

    return "\n".join(lines)


def save_eval_report(report: str, path: Path) -> None:
    """Append evaluation report to a markdown file.

    Args:
        report: Markdown report content.
        path: File path to write to (appends if exists).
    """
    with open(path, "a") as f:
        f.write(f"\n\n{report}\n")
