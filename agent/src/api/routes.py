"""API routes — HTTP and WebSocket endpoints for triage.

POST /api/triage — synchronous triage request
WS   /ws/triage  — streaming triage with node-by-node updates
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse

from src.agent.graph import build_and_compile
from src.agent.timing import get_node_timings, reset_node_timings
from src.agent.token_counter import get_token_counter
from src.api.schemas import (
    FeedbackRequest,
    FeedbackResponse,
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

        initial_state: dict[str, Any] = {
            "query": request.query,
            "patient_id": request.patient_id,
        }

        graph = build_and_compile()
        final_state = await graph.ainvoke(initial_state)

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

    try:
        while True:
            data = await websocket.receive_text()
            request = json.loads(data)

            query = request.get("query", "")
            patient_id = request.get("patient_id", "")

            initial_state: dict[str, Any] = {
                "query": query,
                "patient_id": patient_id,
            }

            graph = build_and_compile()

            async for event in graph.astream(initial_state, stream_mode="updates"):
                for node_name, node_output in event.items():
                    serialized = _serialize_node_output(node_output)
                    msg = WebSocketMessage(
                        node=node_name,
                        status="complete",
                        data=serialized,
                    )
                    await websocket.send_json(msg.model_dump())

            # Send terminal message
            await websocket.send_json(
                WebSocketMessage(node="complete", status="complete", data={}).model_dump()
            )

    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")
    except Exception:
        logger.exception("WebSocket error")
        await websocket.close(code=1011)


_feedback_store: dict[str, dict[str, Any]] = {}


@router.post("/api/feedback", response_model=FeedbackResponse)
async def submit_feedback(request: FeedbackRequest) -> FeedbackResponse:
    """Record user feedback (thumbs up/down) for a triage response."""
    feedback_id = str(uuid.uuid4())
    ts = time.time()

    record: dict[str, Any] = {
        "id": feedback_id,
        "message_id": request.message_id,
        "rating": request.rating,
        "session_id": request.session_id,
        "timestamp": ts,
    }
    _feedback_store[feedback_id] = record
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


def _serialize_node_output(output: Any) -> dict[str, Any]:
    """Convert node output to JSON-serializable dict."""
    if isinstance(output, dict):
        return {k: _serialize_state_value(v) for k, v in output.items()}
    if hasattr(output, "model_dump"):
        return dict(output.model_dump())
    return {"raw": str(output)}
