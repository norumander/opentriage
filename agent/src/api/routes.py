"""API routes — HTTP and WebSocket endpoints for triage.

POST /api/triage — synchronous triage request
WS   /ws/triage  — streaming triage with node-by-node updates
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import time
import uuid
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse

from src.agent.graph import build_and_compile
from src.agent.memory import ConversationTurn, add_turn, get_history
from src.agent.timing import get_node_timings, reset_node_timings
from src.agent.token_counter import get_token_counter
from src.api.schemas import (
    EvalCaseResult,
    EvalDashboardResponse,
    EvalRunSummary,
    FeedbackRequest,
    FeedbackResponse,
    SystemErrorResponse,
    ToolDetailResponse,
    TriageRequest,
    TriageResponse,
    VerificationFindingResponse,
    WebSocketMessage,
)

router = APIRouter()
logger = logging.getLogger(__name__)


def _serialize_state_value(value: Any) -> Any:
    """Convert non-JSON-serializable state values."""
    if hasattr(value, "value"):
        return value.value
    if hasattr(value, "model_dump"):
        return value.model_dump()
    return value


def _state_to_response(state: dict[str, Any]) -> TriageResponse:
    """Map final graph state to API response model."""
    findings = state.get("verification_findings", [])
    finding_responses = []
    for f in findings:
        d = f.model_dump() if hasattr(f, "model_dump") else f if isinstance(f, dict) else {}
        finding_responses.append(
            VerificationFindingResponse(
                severity=str(d.get("severity", "")),
                check_name=str(d.get("check_name", "")),
                message=str(d.get("message", "")),
            )
        )

    sys_errors = state.get("system_errors", [])
    error_responses = []
    for e in sys_errors:
        d = e.model_dump() if hasattr(e, "model_dump") else e if isinstance(e, dict) else {}
        error_responses.append(
            SystemErrorResponse(
                error_type=str(d.get("error_type", "")),
                node=str(d.get("node", "")),
                message=str(d.get("message", "")),
            )
        )

    tool_details_raw = state.get("tool_details", [])
    tool_detail_responses = []
    for td in tool_details_raw:
        d = td.model_dump() if hasattr(td, "model_dump") else td if isinstance(td, dict) else {}
        tool_detail_responses.append(
            ToolDetailResponse(
                tool_name=str(d.get("tool_name", "")),
                success=bool(d.get("success", False)),
                error=d.get("error"),
                data_summary=str(d.get("data_summary", "")),
                source_references=list(d.get("source_references", [])),
            )
        )

    classification = state.get("classification", "GENERAL")
    if hasattr(classification, "value"):
        classification = classification.value

    return TriageResponse(
        response=state.get("response", ""),
        citations=state.get("citations", []),
        classification=str(classification),
        confidence=float(state.get("confidence", 0.0)),
        blocked=bool(state.get("blocked", False)),
        verification_findings=finding_responses,
        system_errors=error_responses,
        confidence_assessed=bool(state.get("confidence_assessed", True)),
        tool_details=tool_detail_responses,
    )


@router.post("/api/triage", response_model=TriageResponse)
async def triage(request: TriageRequest) -> TriageResponse | JSONResponse:
    """Process a triage query synchronously.

    Runs the full 8-node agent graph and returns the final response
    with timing and cost instrumentation.
    """
    try:
        reset_node_timings()
        counter = get_token_counter()
        counter.reset()
        start = time.perf_counter()

        # Load conversation history if session_id provided
        conversation_history: list[dict[str, str]] = []
        if request.session_id:
            turns = get_history(request.session_id)
            conversation_history = [
                {
                    "deidentified_query": t.deidentified_query,
                    "classification": t.classification,
                    "response_summary": t.response_summary,
                }
                for t in turns
            ]

        initial_state: dict[str, Any] = {
            "query": request.query,
            "patient_id": request.patient_id,
            "session_id": request.session_id or "",
            "conversation_history": conversation_history,
        }

        graph = build_and_compile()
        final_state = await graph.ainvoke(initial_state)

        # Persist turn to memory store
        if request.session_id:
            response_text = final_state.get("response", "")
            add_turn(
                request.session_id,
                ConversationTurn(
                    deidentified_query=final_state.get("deidentified_query", "")
                    or request.query[:200],
                    classification=str(
                        getattr(final_state.get("classification", ""), "value", "GENERAL")
                    ),
                    response_summary=response_text[:200],
                ),
            )

        latency_ms = (time.perf_counter() - start) * 1000
        node_timings = get_node_timings()
        totals = counter.get_totals()

        response = _state_to_response(final_state)
        response.latency_ms = latency_ms
        response.node_timings = node_timings
        response.token_usage = {
            "input_tokens": int(totals["input_tokens"]),
            "output_tokens": int(totals["output_tokens"]),
        }
        response.cost_usd = float(totals["cost_usd"])

        return response
    except Exception:
        logger.exception("Triage request failed")
        return JSONResponse(
            status_code=500,
            content={"error": "Internal server error during triage processing"},
        )


@router.websocket("/ws/triage")
async def triage_ws(websocket: WebSocket) -> None:
    """Stream triage results via WebSocket.

    Sends node-by-node progress updates as the graph executes.
    Message format: {"node": "sanitize", "status": "complete", "data": {...}}
    """
    await websocket.accept()
    ws_timeout = float(os.getenv("WS_GRAPH_TIMEOUT_S", "30"))

    try:
        while True:
            data = await websocket.receive_text()
            request = json.loads(data)

            query = request.get("query", "")
            patient_id = request.get("patient_id", "")
            session_id = request.get("session_id", "")

            # Reset instrumentation per message (HTTP handler does this too)
            reset_node_timings()
            counter = get_token_counter()
            counter.reset()

            # Load conversation history if session_id provided
            conversation_history: list[dict[str, str]] = []
            if session_id:
                turns = get_history(session_id)
                conversation_history = [
                    {
                        "deidentified_query": t.deidentified_query,
                        "classification": t.classification,
                        "response_summary": t.response_summary,
                    }
                    for t in turns
                ]

            initial_state: dict[str, Any] = {
                "query": query,
                "patient_id": patient_id,
                "session_id": session_id,
                "conversation_history": conversation_history,
            }

            graph = build_and_compile()
            final_ws_state: dict[str, Any] = {}

            try:
                async with asyncio.timeout(ws_timeout):
                    async for event in graph.astream(initial_state, stream_mode="updates"):
                        for node_name, node_output in event.items():
                            if isinstance(node_output, dict):
                                final_ws_state.update(node_output)
                            serialized = _serialize_node_output(node_output)
                            msg = WebSocketMessage(
                                node=node_name,
                                status="complete",
                                data=serialized,
                            )
                            await websocket.send_json(msg.model_dump())
            except TimeoutError:
                logger.warning("WebSocket graph execution timed out after %ss", ws_timeout)
                await websocket.send_json(
                    WebSocketMessage(
                        node="error",
                        status="error",
                        data={"error": f"Triage timed out after {ws_timeout}s"},
                    ).model_dump()
                )
                continue

            # Persist turn to memory store after streaming completes
            if session_id:
                response_text = final_ws_state.get("response", "")
                add_turn(
                    session_id,
                    ConversationTurn(
                        deidentified_query=final_ws_state.get("deidentified_query", "")
                        or query[:200],
                        classification=str(
                            getattr(final_ws_state.get("classification", ""), "value", "GENERAL")
                        ),
                        response_summary=response_text[:200],
                    ),
                )

            # Send terminal message
            await websocket.send_json(
                WebSocketMessage(node="complete", status="complete", data={}).model_dump()
            )

    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")
    except Exception:
        logger.exception("WebSocket error")
        await websocket.close(code=1011)


_FEEDBACK_PATH = os.getenv("FEEDBACK_JSONL_PATH", "data/feedback.jsonl")


@router.post("/api/feedback", response_model=FeedbackResponse)
async def submit_feedback(request: FeedbackRequest) -> FeedbackResponse:
    """Record user feedback (thumbs up/down) for a triage response."""
    from pathlib import Path

    feedback_id = str(uuid.uuid4())
    ts = time.time()

    record: dict[str, Any] = {
        "id": feedback_id,
        "message_id": request.message_id,
        "rating": request.rating,
        "session_id": request.session_id,
        "timestamp": ts,
    }

    # Persist to append-only JSONL file
    feedback_path = Path(_FEEDBACK_PATH)
    feedback_path.parent.mkdir(parents=True, exist_ok=True)
    with open(feedback_path, "a") as f:
        f.write(json.dumps(record) + "\n")

    logger.info(
        "Feedback recorded: %s rating=%s message=%s",
        feedback_id,
        request.rating,
        request.message_id,
    )

    return FeedbackResponse(
        id=feedback_id,
        message_id=request.message_id,
        rating=request.rating,
        timestamp=ts,
    )


@router.get("/api/eval/dashboard", response_model=EvalDashboardResponse)
async def eval_dashboard() -> EvalDashboardResponse:
    """Return eval history and latest per-case results for the dashboard."""
    from pathlib import Path

    from src.eval.history import load_history

    docs_dir = Path(__file__).resolve().parent.parent.parent / "docs"
    history_path = docs_dir / "eval-history.jsonl"
    reports_dir = docs_dir / "eval-reports"

    # Load history
    raw_history = load_history(history_path)
    history = [EvalRunSummary(**entry) for entry in raw_history]
    latest_run = history[-1] if history else None

    # Find latest JSON results file
    cases: list[EvalCaseResult] = []
    if reports_dir.exists():
        json_files = sorted(reports_dir.glob("eval-results-*.json"), reverse=True)
        if json_files:
            import json as json_mod

            with open(json_files[0]) as f:
                raw_cases = json_mod.load(f)
            cases = [EvalCaseResult(**c) for c in raw_cases]

    return EvalDashboardResponse(
        history=history,
        cases=cases,
        latest_run=latest_run,
    )


def _serialize_node_output(output: Any) -> dict[str, Any]:
    """Convert node output to JSON-serializable dict."""
    if isinstance(output, dict):
        return {k: _serialize_state_value(v) for k, v in output.items()}
    if hasattr(output, "model_dump"):
        return dict(output.model_dump())
    return {"raw": str(output)}
