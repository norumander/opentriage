"""Agent state definitions for the OpenTriage graph.

All nodes read from and write to AgentState. This is the single source
of truth for data flowing through the 8-node pipeline.

Uses TypedDict so LangGraph passes a dict (with .get() support) to nodes.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any, TypedDict

from pydantic import BaseModel, Field


class QueryClassification(StrEnum):
    """How the classify node categorizes incoming queries."""

    SYMPTOM = "SYMPTOM"
    MEDICATION = "MEDICATION"
    GENERAL = "GENERAL"
    OUT_OF_SCOPE = "OUT_OF_SCOPE"
    UNSAFE = "UNSAFE"


class VerificationSeverity(StrEnum):
    """Severity levels for verification findings."""

    HARD_BLOCK = "HARD_BLOCK"
    SOFT_FLAG = "SOFT_FLAG"
    INFO = "INFO"


class VerificationFinding(BaseModel):
    """A single finding from the verification pipeline."""

    severity: VerificationSeverity
    check_name: str = Field(description="Which check produced this finding")
    message: str = Field(description="Human-readable description")
    details: dict[str, Any] = Field(default_factory=dict)
    source: str = Field(default="", description="inline or llm_judge")


class SystemError(BaseModel):
    """A non-clinical error from tool failures, parse errors, or timeouts."""

    error_type: str = Field(description="parse_error, tool_failure, or timeout")
    node: str = Field(description="Which pipeline node produced this error")
    message: str = Field(description="Human-readable error description")


class AgentState(TypedDict, total=False):
    """State dict passed through every node in the LangGraph pipeline.

    Nodes modify specific fields — each node's docstring declares which
    fields it reads and writes. All fields are optional (total=False)
    so nodes only need to return the fields they set.
    """

    # --- Input ---
    query: str
    patient_id: str
    session_id: str
    conversation_history: list[dict[str, str]]

    # --- Sanitize ---
    sanitized: bool
    injection_detected: bool

    # --- Classify ---
    classification: QueryClassification

    # --- Deidentify ---
    deidentified_query: str
    phi_map: dict[str, str]

    # --- Execute Tools ---
    tool_results: list[dict[str, Any]]
    tools_called: list[str]
    tool_details: list[dict[str, Any]]

    # --- Verify ---
    verification_findings: list[VerificationFinding]
    has_hard_block: bool
    confidence: float
    confidence_assessed: bool

    # --- System ---
    system_errors: list[SystemError]

    # --- Synthesize ---
    response: str
    citations: list[str]
    blocked: bool
    block_reason: str
