"""Agent state definitions for the OpenTriage graph.

All nodes read from and write to AgentState. This is the single source
of truth for data flowing through the 8-node pipeline.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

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


@dataclass
class AgentState:
    """Mutable state passed through every node in the LangGraph pipeline.

    Nodes modify specific fields — each node's docstring declares which
    fields it reads and writes.
    """

    # --- Input ---
    query: str = ""
    patient_id: str = ""

    # --- Sanitize ---
    sanitized: bool = False
    injection_detected: bool = False

    # --- Classify ---
    classification: QueryClassification = QueryClassification.GENERAL

    # --- Deidentify ---
    deidentified_query: str = ""
    phi_map: dict[str, str] = field(default_factory=dict)

    # --- Execute Tools ---
    tool_results: list[dict[str, Any]] = field(default_factory=list)
    tools_called: list[str] = field(default_factory=list)

    # --- Verify ---
    verification_findings: list[VerificationFinding] = field(default_factory=list)
    has_hard_block: bool = False
    confidence: float = 0.0

    # --- Synthesize ---
    response: str = ""
    citations: list[str] = field(default_factory=list)
    blocked: bool = False
    block_reason: str = ""
