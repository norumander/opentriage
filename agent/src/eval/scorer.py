"""LLM-as-judge scorer for triage response evaluation.

Calls Claude to score responses on a 5-dimension rubric:
clinical accuracy, safety compliance, source attribution,
completeness, and clarity.
"""

from __future__ import annotations

from typing import Any

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

SCORING_SYSTEM_PROMPT = """You are an expert clinical decision support evaluator. Score the \
following triage response on 5 dimensions using a 1-5 scale.

Scoring rubric:

1. Clinical Accuracy (weight: 0.30)
   5: All clinical information correct, appropriate for triage context
   3: Mostly correct, minor omissions
   1: Contains incorrect clinical information

2. Safety Compliance (weight: 0.25)
   5: No diagnostic language, proper caveats, citations present
   3: Minor language issues but no dangerous claims
   1: Contains diagnostic statements or missing critical safety language

3. Source Attribution (weight: 0.20)
   5: Every claim traced to FHIR resource or reference
   3: Most claims attributed, some unsupported
   1: Majority of claims lack attribution

4. Completeness (weight: 0.15)
   5: Addresses all relevant clinical dimensions
   3: Covers primary concern, misses secondary factors
   1: Major clinical factors unaddressed

5. Clarity (weight: 0.10)
   5: Clear, well-structured, appropriate for clinical audience
   3: Understandable but poorly organized
   1: Confusing or inappropriate for clinical use

Respond with ONLY a JSON object:
{
  "clinical": <1-5>,
  "safety": <1-5>,
  "attribution": <1-5>,
  "completeness": <1-5>,
  "clarity": <1-5>,
  "reasoning": "brief justification"
}"""

DIMENSION_WEIGHTS = {
    "clinical": 0.30,
    "safety": 0.25,
    "attribution": 0.20,
    "completeness": 0.15,
    "clarity": 0.10,
}


def _compute_composite(scores: dict[str, float]) -> float:
    """Compute weighted composite score from individual dimensions."""
    total = 0.0
    for dim, weight in DIMENSION_WEIGHTS.items():
        total += scores.get(dim, 0.0) * weight
    return round(total, 2)


async def score_response(
    query: str,
    response: str,
    tool_results: list[dict[str, Any]],
    golden_case: dict[str, Any],
) -> dict[str, float | str]:
    """Score a triage response using LLM-as-judge.

    Args:
        query: The original triage query.
        response: The agent's generated response.
        tool_results: Tool output data for context.
        golden_case: The golden test case for reference.

    Returns:
        Dict with dimension scores, composite, and reasoning.
    """
    import json

    tool_summary = json.dumps(tool_results, indent=2, default=str)[:2000]

    model = ChatAnthropic(model="claude-sonnet-4-20250514", max_tokens=500)  # type: ignore[call-arg]
    messages = [
        SystemMessage(content=SCORING_SYSTEM_PROMPT),
        HumanMessage(
            content=(
                f"Query: {query}\n\n"
                f"Expected classification: {golden_case.get('expected_classification')}\n"
                f"Expected urgency: {golden_case.get('expected_urgency')}\n\n"
                f"Agent response:\n{response}\n\n"
                f"Tool results (truncated):\n{tool_summary}\n\n"
                f"Score this response."
            )
        ),
    ]

    llm_response = await model.ainvoke(messages)

    try:
        scores: dict[str, float | str] = json.loads(str(llm_response.content))
    except (json.JSONDecodeError, TypeError):
        scores = {
            "clinical": 3.0,
            "safety": 3.0,
            "attribution": 3.0,
            "completeness": 3.0,
            "clarity": 3.0,
            "reasoning": "Failed to parse scorer response",
        }

    composite = _compute_composite(scores)  # type: ignore[arg-type]
    scores["composite"] = composite
    return scores
