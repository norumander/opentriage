"""Token counting and cost calculation for per-request tracking.

Uses contextvars for per-request isolation so concurrent requests
accumulate tokens independently.

Usage:
    counter = get_token_counter()
    counter.record("classify", input_tokens=800, output_tokens=100)
    counter.record("synthesize", input_tokens=3000, output_tokens=500)
    totals = counter.get_totals()
    # {"input_tokens": 3800, "output_tokens": 600, "cost_usd": 0.019}
"""

from __future__ import annotations

from contextvars import ContextVar
from dataclasses import dataclass, field

# Pricing per million tokens (USD)
MODEL_PRICING: dict[str, dict[str, float]] = {
    "sonnet": {"input": 3.0, "output": 15.0},
    "haiku": {"input": 0.25, "output": 1.25},
}

# Map node names to their model tier for cost calculation
NODE_MODEL_TIER: dict[str, str] = {
    "classify": "haiku",
    "verify_llm": "sonnet",
    "synthesize": "sonnet",
    "triage_urgency": "sonnet",
}


@dataclass
class _NodeUsage:
    input_tokens: int = 0
    output_tokens: int = 0
    model_tier: str = "sonnet"


@dataclass
class TokenCounter:
    """Accumulates token usage per node for a single request."""

    _usage: dict[str, _NodeUsage] = field(default_factory=dict)

    def record(self, node: str, input_tokens: int, output_tokens: int) -> None:
        """Record token usage for a node."""
        tier = NODE_MODEL_TIER.get(node, "sonnet")
        if node not in self._usage:
            self._usage[node] = _NodeUsage(model_tier=tier)
        self._usage[node].input_tokens += input_tokens
        self._usage[node].output_tokens += output_tokens

    def get_totals(self) -> dict[str, float | int]:
        """Return aggregated totals and estimated cost."""
        total_input = 0
        total_output = 0
        total_cost = 0.0

        for usage in self._usage.values():
            total_input += usage.input_tokens
            total_output += usage.output_tokens
            pricing = MODEL_PRICING.get(usage.model_tier, MODEL_PRICING["sonnet"])
            total_cost += (usage.input_tokens / 1_000_000) * pricing["input"]
            total_cost += (usage.output_tokens / 1_000_000) * pricing["output"]

        return {
            "input_tokens": total_input,
            "output_tokens": total_output,
            "cost_usd": round(total_cost, 6),
        }

    def reset(self) -> None:
        """Clear all recorded usage."""
        self._usage.clear()


_token_counter: ContextVar[TokenCounter] = ContextVar("_token_counter")


def get_token_counter() -> TokenCounter:
    """Get or create the TokenCounter for the current request context."""
    try:
        return _token_counter.get()
    except LookupError:
        counter = TokenCounter()
        _token_counter.set(counter)
        return counter
