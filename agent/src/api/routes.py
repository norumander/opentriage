"""API routes — HTTP and WebSocket endpoints for triage.

POST /api/triage — synchronous triage request
WS   /ws/triage  — streaming triage with node-by-node updates
"""

from __future__ import annotations

import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from src.agent.state import AgentState
from src.api.schemas import TriageRequest, TriageResponse

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/api/triage", response_model=TriageResponse)
async def triage(request: TriageRequest) -> TriageResponse:
    """Process a triage query synchronously.

    Runs the full 8-node agent graph and returns the final response.
    """
    # TODO(feat): Wire up actual graph execution
    # For now, return a placeholder that demonstrates the response shape
    _ = AgentState(query=request.query, patient_id=request.patient_id)

    return TriageResponse(
        response="Triage processing not yet implemented. Graph execution pending.",
        citations=[],
        classification="GENERAL",
        confidence=0.0,
        blocked=False,
        verification_findings=[],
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

            _query = request.get("query", "")  # TODO(feat): use in graph execution
            _patient_id = request.get("patient_id", "")  # TODO(feat): use in graph execution

            # TODO(feat): Wire up streaming graph execution
            # Send progress updates per node
            await websocket.send_json({
                "node": "sanitize",
                "status": "complete",
                "data": {"injection_detected": False},
            })

            await websocket.send_json({
                "node": "complete",
                "status": "complete",
                "data": {
                    "response": "Streaming triage not yet implemented.",
                    "citations": [],
                },
            })

    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")
    except Exception:
        logger.exception("WebSocket error")
        await websocket.close(code=1011)
