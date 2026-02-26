"""API request and response Pydantic models."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class TriageRequest(BaseModel):
    """Request body for POST /api/triage."""

    query: str = Field(description="The clinical triage query", min_length=1, max_length=2000)
    patient_id: str = Field(description="FHIR Patient UUID")
    session_id: str | None = Field(default=None, description="Optional session ID for continuity")


class VerificationFindingResponse(BaseModel):
    """A single verification finding in the API response."""

    severity: str
    check_name: str
    message: str


class SystemErrorResponse(BaseModel):
    """A non-clinical system error (parse failure, tool error, timeout)."""

    error_type: str
    node: str
    message: str


class ToolDetailResponse(BaseModel):
    """Per-tool execution summary for the UI."""

    tool_name: str
    success: bool
    error: str | None = None
    data_summary: str = ""
    source_references: list[str] = Field(default_factory=list)


class TriageResponse(BaseModel):
    """Response body for POST /api/triage."""

    response: str = Field(description="The triage assessment text")
    citations: list[str] = Field(description="FHIR resource IDs referenced")
    classification: str = Field(description="Query classification category")
    confidence: float = Field(description="Confidence score 0.0-1.0")
    blocked: bool = Field(description="Whether the query was blocked")
    verification_findings: list[VerificationFindingResponse] = Field(
        default_factory=list, description="Safety verification results"
    )
    system_errors: list[SystemErrorResponse] = Field(
        default_factory=list, description="Non-clinical system errors"
    )
    confidence_assessed: bool = Field(default=True, description="Whether confidence was assessed")
    tool_details: list[ToolDetailResponse] = Field(
        default_factory=list, description="Per-tool execution summaries"
    )
    latency_ms: float = Field(default=0.0, description="Total request latency in milliseconds")
    node_timings: dict[str, float] = Field(
        default_factory=dict, description="Per-node execution time in milliseconds"
    )
    token_usage: dict[str, int] = Field(
        default_factory=dict, description="Token counts: input_tokens, output_tokens"
    )
    cost_usd: float = Field(default=0.0, description="Estimated cost in USD for this query")


class WebSocketMessage(BaseModel):
    """Message format for WebSocket streaming updates."""

    node: str = Field(description="Current graph node name")
    status: str = Field(description="Node status: running | complete | error")
    data: dict[str, Any] = Field(default_factory=dict)


class FeedbackRequest(BaseModel):
    """Request body for POST /api/feedback."""

    message_id: str = Field(description="ID of the chat message being rated")
    rating: str = Field(description="Thumbs up or down", pattern="^(up|down)$")
    session_id: str | None = Field(default=None, description="Optional session ID")


class FeedbackResponse(BaseModel):
    """Response body for POST /api/feedback."""

    id: str = Field(description="Unique feedback record ID")
    message_id: str = Field(description="ID of the rated message")
    rating: str = Field(description="up or down")
    timestamp: float = Field(description="Unix timestamp of submission")


class ErrorResponse(BaseModel):
    """Standard error response."""

    error: str
    detail: str | None = None


# --- Eval Dashboard ---


class EvalCaseResult(BaseModel):
    """Per-case eval result for the dashboard."""

    case_name: str
    clinical: float = 0
    safety: float = 0
    attribution: float = 0
    completeness: float = 0
    clarity: float = 0
    composite: float = 0
    total_latency_ms: float | None = None
    cost_usd: float | None = None


class EvalRunSummary(BaseModel):
    """Summary of a single eval run from history."""

    timestamp: str
    num_cases: int = 0
    mean_composite: float = 0
    min_composite: float = 0
    p50_composite: float = 0
    pass_rate: float = 0
    p50_latency_ms: float | None = None
    max_latency_ms: float | None = None
    mean_cost_usd: float | None = None


class EvalDashboardResponse(BaseModel):
    """Response for GET /api/eval/dashboard."""

    history: list[EvalRunSummary] = Field(default_factory=list)
    cases: list[EvalCaseResult] = Field(default_factory=list)
    latest_run: EvalRunSummary | None = None
