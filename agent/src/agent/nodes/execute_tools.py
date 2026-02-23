"""Execute tools node — dispatch FHIR queries and external API calls.

Reads: classification, patient_id, deidentified_query
Writes: tool_results, tools_called
"""

from __future__ import annotations

from typing import Any

from src.agent.state import QueryClassification

# Tool dispatch mapping — determines which tools to call per classification
TOOL_DISPATCH: dict[str, list[str]] = {
    QueryClassification.SYMPTOM: [
        "patient_summary",
        "vitals",
        "medications",
        "triage_urgency",
    ],
    QueryClassification.MEDICATION: [
        "patient_summary",
        "medications",
        "drug_interactions",
    ],
    QueryClassification.GENERAL: [
        "patient_summary",
    ],
}


async def execute_tools(state: dict[str, Any]) -> dict[str, Any]:
    """Run the appropriate tools based on query classification.

    Tool selection is deterministic based on classification. Each tool
    is called with the patient_id and returns a ToolOutput dict.
    """
    classification = state.get("classification", QueryClassification.GENERAL)
    _patient_id = state.get("patient_id", "")  # TODO(feat): pass to tool execution
    tool_names = TOOL_DISPATCH.get(classification, ["patient_summary"])

    # TODO(feat): Implement actual tool execution with async gather
    # For now, collect tool names and return empty results
    tool_results: list[dict[str, Any]] = []
    tools_called: list[str] = []

    for tool_name in tool_names:
        tools_called.append(tool_name)
        tool_results.append({
            "tool_name": tool_name,
            "success": False,
            "data": {},
            "error": "Tool execution not yet implemented",
            "source_references": [],
        })

    return {
        "tool_results": tool_results,
        "tools_called": tools_called,
    }
