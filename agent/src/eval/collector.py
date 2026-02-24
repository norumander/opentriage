"""Eval results collector — accumulates per-case scores during a session.

Module-level list that eval tests append to. The conftest session-finish
hook reads results via ``get_results()`` to generate reports.
"""

from __future__ import annotations

from typing import Any

_results: list[dict[str, Any]] = []


def record_result(scores: dict[str, Any]) -> None:
    """Append a scored result for one eval case."""
    _results.append(dict(scores))


def get_results() -> list[dict[str, Any]]:
    """Return all collected results (shallow copies)."""
    return list(_results)


def reset() -> None:
    """Clear all collected results. Called at session start."""
    _results.clear()
