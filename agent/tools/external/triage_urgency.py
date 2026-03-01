"""Triage urgency classification tool — LLM-powered urgency assessment.

Uses Claude to classify urgency based on symptoms and patient context.
"""

from __future__ import annotations

import json
import os
from typing import Any

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import Field

from src.agent.llm_retry import invoke_with_retry
from src.agent.token_counter import get_token_counter
from tools.base import BaseTool, ToolInput, ToolOutput

URGENCY_MODEL = os.getenv("TRIAGE_URGENCY_MODEL", "claude-sonnet-4-20250514")

URGENCY_SYSTEM_PROMPT = """You are a clinical urgency classifier. Given symptoms and patient \
context, classify the urgency level.

Respond with ONLY a JSON object:
{
  "urgency_level": "emergent|urgent|semi-urgent|non-urgent",
  "reasoning": "brief clinical reasoning",
  "recommended_timeframe": "Immediate|Within 1 hour|Within 4 hours|Within 24 hours",
  "red_flags": ["list of concerning findings"],
  "confidence": 0.0-1.0
}

Urgency levels:
- emergent: Life-threatening, needs immediate intervention (ESI 1-2)
- urgent: Serious, needs evaluation within 1 hour (ESI 3)
- semi-urgent: Needs evaluation within 4 hours (ESI 4)
- non-urgent: Can wait for scheduled appointment (ESI 5)

Clinical calibration notes:
- New-onset vertigo or dizziness: classify as at least semi-urgent even when \
positional and without focal neurological deficits, because central causes \
(posterior stroke, TIA) must be excluded and fall risk requires timely assessment.
- Do not downgrade to non-urgent based solely on a benign-sounding pattern \
(e.g. brief positional episodes) without confirmed prior workup."""


class TriageUrgencyInput(ToolInput):
    """Input for urgency classification."""

    symptoms: str = Field(description="Deidentified symptom description")
    patient_context: dict[str, Any] = Field(
        default_factory=dict, description="Age group, conditions, vitals summary"
    )
    patient_id: str = Field(default="", description="Not used directly")


class TriageUrgencyTool(BaseTool):
    """Classify triage urgency using LLM analysis."""

    name = "triage_urgency"

    async def _execute(self, tool_input: ToolInput) -> ToolOutput:
        urgency_input = TriageUrgencyInput(**tool_input.model_dump())

        model = ChatAnthropic(model=URGENCY_MODEL, max_tokens=300)  # type: ignore[call-arg]
        messages = [
            SystemMessage(content=URGENCY_SYSTEM_PROMPT),
            HumanMessage(
                content=(
                    f"Symptoms: {urgency_input.symptoms}\n"
                    f"Patient context: {json.dumps(urgency_input.patient_context)}"
                )
            ),
        ]

        response = await invoke_with_retry(model, messages, node="triage_urgency")

        # Record token usage for cost tracking
        metadata = getattr(response, "response_metadata", None)
        if isinstance(metadata, dict):
            usage = metadata.get("usage", {})
            if isinstance(usage, dict) and usage:
                counter = get_token_counter()
                counter.record(
                    "triage_urgency",
                    input_tokens=usage.get("input_tokens", 0),
                    output_tokens=usage.get("output_tokens", 0),
                )

        try:
            result: dict[str, Any] = json.loads(str(response.content))
        except (json.JSONDecodeError, TypeError):
            result = {
                "urgency_level": "semi-urgent",
                "reasoning": "Unable to parse urgency assessment",
                "recommended_timeframe": "Within 4 hours",
                "red_flags": [],
                "confidence": 0.3,
            }

        return ToolOutput(
            tool_name=self.name,
            success=True,
            data=result,
            source_references=["llm_assessment"],
        )
