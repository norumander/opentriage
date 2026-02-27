"""LangGraph StateGraph definition for the OpenTriage agent.

Wires the 8-node pipeline with conditional routing:
- sanitize → classify (or synthesize if injection detected)
- classify → deidentify (or synthesize if out-of-scope/unsafe)
- verify_inline → synthesize (if hard-block) or verify_llm
- verify_llm → synthesize (if low confidence) or rehydrate
"""

from __future__ import annotations

import inspect
import os
from typing import Any

from langgraph.graph import END, StateGraph

from src.agent.nodes.classify import classify
from src.agent.nodes.deidentify import deidentify
from src.agent.nodes.execute_tools import execute_tools
from src.agent.nodes.rehydrate import rehydrate
from src.agent.nodes.sanitize import sanitize
from src.agent.nodes.synthesize import synthesize
from src.agent.nodes.verify_inline import verify_inline
from src.agent.nodes.verify_llm import verify_llm
from src.agent.state import AgentState
from src.agent.timing import node_timer


def _timed(name: str, fn: Any) -> Any:
    """Wrap a node function with timing instrumentation."""

    async def wrapper(state: dict[str, Any]) -> dict[str, Any]:
        async with node_timer(name):
            result = fn(state)
            if inspect.isawaitable(result):
                result = await result
            return result  # type: ignore[no-any-return]

    wrapper.__name__ = fn.__name__
    return wrapper


def _route_after_sanitize(state: dict[str, Any]) -> str:
    """Route to synthesize (blocked) if injection detected, else classify."""
    if state.get("injection_detected", False):
        return "synthesize"
    return "classify"


def _route_after_classify(state: dict[str, Any]) -> str:
    """Route out-of-scope and unsafe queries directly to synthesize."""
    classification = state.get("classification", "")
    if classification in ("OUT_OF_SCOPE", "UNSAFE"):
        return "synthesize"
    return "deidentify"


def _route_after_verify_inline(state: dict[str, Any]) -> str:
    """Route to synthesize if hard-block detected, else continue."""
    if state.get("has_hard_block", False):
        return "synthesize"
    return "verify_llm"


_CONFIDENCE_THRESHOLD = float(os.getenv("TRIAGE_CONFIDENCE_THRESHOLD", "0.6"))


def _route_after_verify_llm(state: dict[str, Any]) -> str:
    """Route to synthesize if confidence too low, else rehydrate."""
    confidence = state.get("confidence", 0.0)
    if confidence < _CONFIDENCE_THRESHOLD:
        return "synthesize"
    return "rehydrate"


def build_graph() -> StateGraph:  # type: ignore[type-arg]
    """Construct and compile the triage agent graph."""
    graph: StateGraph = StateGraph(AgentState)  # type: ignore[type-arg]

    # Add nodes wrapped with timing instrumentation
    graph.add_node("sanitize", _timed("sanitize", sanitize))
    graph.add_node("classify", _timed("classify", classify))
    graph.add_node("deidentify", _timed("deidentify", deidentify))
    graph.add_node("execute_tools", _timed("execute_tools", execute_tools))
    graph.add_node("verify_inline", _timed("verify_inline", verify_inline))
    graph.add_node("verify_llm", _timed("verify_llm", verify_llm))
    graph.add_node("rehydrate", _timed("rehydrate", rehydrate))
    graph.add_node("synthesize", _timed("synthesize", synthesize))

    # Set entry point
    graph.set_entry_point("sanitize")

    # Conditional edges
    graph.add_conditional_edges("sanitize", _route_after_sanitize)
    graph.add_conditional_edges("classify", _route_after_classify)

    # Linear edges
    graph.add_edge("deidentify", "execute_tools")
    graph.add_edge("execute_tools", "verify_inline")

    # Conditional after verification
    graph.add_conditional_edges("verify_inline", _route_after_verify_inline)
    graph.add_conditional_edges("verify_llm", _route_after_verify_llm)

    # Rehydrate always leads to synthesize
    graph.add_edge("rehydrate", "synthesize")

    # Synthesize is terminal
    graph.add_edge("synthesize", END)

    return graph


# Cache the compiled graph to avoid recompilation on every request
_compiled_graph: Any = None


def build_and_compile() -> Any:
    """Build the graph and compile it, caching the result.

    Returns a LangGraph ``CompiledGraph`` that supports ``.ainvoke()``
    and ``.astream()``.
    """
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_graph().compile()
    return _compiled_graph


def reset_compiled_graph() -> None:
    """Clear the cached compiled graph (used in tests)."""
    global _compiled_graph
    _compiled_graph = None
