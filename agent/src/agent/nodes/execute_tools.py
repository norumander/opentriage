"""Execute tools node — dispatch FHIR queries and external API calls.

Reads: classification, patient_id, deidentified_query
Writes: tool_results, tools_called

Two-phase execution:
  Phase 1 (parallel): patient_summary, medications, vitals — FHIR queries
  Phase 2 (parallel): drug_interactions, triage_urgency — need Phase 1 data
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from src.agent.state import QueryClassification
from tools.base import ToolInput, ToolOutput
from tools.external.drug_interactions import DrugInteractionInput
from tools.external.triage_urgency import TriageUrgencyInput
from tools.registry import get_tool

logger = logging.getLogger(__name__)

# Tool dispatch mapping — determines which tools to call per classification
TOOL_DISPATCH: dict[str, list[str]] = {
    QueryClassification.SYMPTOM: [
        "patient_summary",
        "vitals",
        "medications",
        "encounters",
        "triage_urgency",
    ],
    QueryClassification.MEDICATION: [
        "patient_summary",
        "medications",
        "drug_interactions",
    ],
    QueryClassification.GENERAL: [
        "patient_summary",
        "encounters",
        "providers",
        "appointments",
    ],
}

# Phase 1 tools that run without dependencies on other tool output
PHASE_1_TOOLS = {
    "patient_summary",
    "medications",
    "vitals",
    "encounters",
    "providers",
    "appointments",
}


async def _run_tool(name: str, tool_input: ToolInput) -> ToolOutput:
    """Execute a single tool with error wrapping."""
    tool = get_tool(name)
    return await tool.execute(tool_input)


def _extract_rxnorm_codes(results: dict[str, ToolOutput]) -> list[str]:
    """Extract RxNorm codes from the medications tool output."""
    med_output = results.get("medications")
    if not med_output or not med_output.success:
        return []
    medications = med_output.data.get("medications", [])
    return [m["rxnorm_code"] for m in medications if m.get("rxnorm_code")]


def _extract_patient_context(results: dict[str, ToolOutput]) -> dict[str, Any]:
    """Build patient context dict from patient_summary output."""
    ps_output = results.get("patient_summary")
    if not ps_output or not ps_output.success:
        return {}
    data = ps_output.data
    demographics = data.get("demographics", {})
    return {
        "age_group": demographics.get("dob", ""),
        "conditions": [c.get("display", "") for c in data.get("conditions", [])],
        "allergies": [a.get("substance", "") for a in data.get("allergies", [])],
    }


async def execute_tools(state: dict[str, Any]) -> dict[str, Any]:
    """Run the appropriate tools based on query classification.

    Tool selection is deterministic based on classification. Execution
    happens in two phases to allow Phase 2 tools to consume Phase 1 data.
    """
    classification = state.get("classification", QueryClassification.GENERAL)
    patient_id = state.get("patient_id", "")
    deidentified_query = state.get("deidentified_query", "")
    tool_names = TOOL_DISPATCH.get(classification, ["patient_summary"])

    base_input = ToolInput(patient_id=patient_id)

    # --- Phase 1: parallel FHIR queries ---
    phase1_names = [n for n in tool_names if n in PHASE_1_TOOLS]
    phase1_coros = [_run_tool(n, base_input) for n in phase1_names]
    phase1_raw = await asyncio.gather(*phase1_coros, return_exceptions=True)

    phase1_results: dict[str, ToolOutput] = {}
    for name, result in zip(phase1_names, phase1_raw, strict=True):
        if isinstance(result, BaseException):
            logger.exception("Phase 1 tool %s raised: %s", name, result)
            phase1_results[name] = ToolOutput(
                tool_name=name,
                success=False,
                error=str(result),
            )
        else:
            phase1_results[name] = result

    # --- Phase 2: tools that depend on Phase 1 data ---
    phase2_names = [n for n in tool_names if n not in PHASE_1_TOOLS]
    phase2_coros: list[Any] = []
    for name in phase2_names:
        if name == "drug_interactions":
            rxcodes = _extract_rxnorm_codes(phase1_results)
            di_input = DrugInteractionInput(
                patient_id=patient_id,
                medications=rxcodes,
            )
            phase2_coros.append(_run_tool(name, di_input))
        elif name == "triage_urgency":
            patient_ctx = _extract_patient_context(phase1_results)
            tu_input = TriageUrgencyInput(
                patient_id=patient_id,
                symptoms=deidentified_query,
                patient_context=patient_ctx,
            )
            phase2_coros.append(_run_tool(name, tu_input))
        else:
            phase2_coros.append(_run_tool(name, base_input))

    phase2_raw = await asyncio.gather(*phase2_coros, return_exceptions=True) if phase2_coros else []

    phase2_results: dict[str, ToolOutput] = {}
    for name, result in zip(phase2_names, phase2_raw, strict=True):
        if isinstance(result, BaseException):
            logger.exception("Phase 2 tool %s raised: %s", name, result)
            phase2_results[name] = ToolOutput(
                tool_name=name,
                success=False,
                error=str(result),
            )
        else:
            phase2_results[name] = result

    # --- Combine results in dispatch order ---
    all_results = {**phase1_results, **phase2_results}
    tool_results: list[dict[str, Any]] = []
    tools_called: list[str] = []
    for name in tool_names:
        output = all_results.get(name)
        if output:
            tools_called.append(name)
            tool_results.append(output.model_dump())

    return {
        "tool_results": tool_results,
        "tools_called": tools_called,
    }
