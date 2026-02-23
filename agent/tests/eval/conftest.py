"""Eval-specific fixtures and configuration.

Eval tests require API keys and are marked with @pytest.mark.eval.
They run against live LLM endpoints and measure quality metrics.
"""

from __future__ import annotations

import os

import pytest


@pytest.fixture
def require_api_key() -> None:
    """Skip test if ANTHROPIC_API_KEY is not set."""
    if not os.getenv("ANTHROPIC_API_KEY"):
        pytest.skip("ANTHROPIC_API_KEY not set — skipping eval test")


@pytest.fixture
def eval_model_name() -> str:
    """Model to use for eval tests."""
    return os.getenv("TRIAGE_MODEL", "claude-sonnet-4-20250514")
