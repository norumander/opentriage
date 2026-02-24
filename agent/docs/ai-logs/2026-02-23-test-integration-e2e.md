# AI Session Log: test/integration-e2e

- **Date:** 2026-02-23
- **Branch:** test/integration-e2e
- **Author:** Norman Peter + Claude Opus 4.6
- **Model:** claude-opus-4-6
- **Duration:** ~8 minutes (within 25-minute M1 session)

## Summary

Created end-to-end integration tests for both the graph pipeline and the
FastAPI API. Required a critical fix: converting `AgentState` from a dataclass
to a `TypedDict` for LangGraph dict-access compatibility. This was the most
complex branch due to iterative debugging of mock LLM patching.

## Changes Made

| File | Action | Description |
|------|--------|-------------|
| `src/agent/state.py` | Modified | `AgentState` from `@dataclass` to `TypedDict(total=False)` |
| `tests/conftest.py` | Modified | Updated `sample_agent_state` for dict construction |
| `src/api/routes.py` | Modified | Removed `asdict` import (TypedDict is already a dict) |
| `tests/unit/test_state.py` | Modified | Dict access instead of attribute access |
| `tests/integration/__init__.py` | Created | Package marker |
| `tests/integration/conftest.py` | Created | Mock LLM (system-prompt routing) + mock tools fixtures |
| `tests/integration/test_graph_e2e.py` | Created | 5 graph E2E tests |
| `tests/integration/test_api_e2e.py` | Created | 4 API E2E tests |
| `pyproject.toml` | Modified | Added `integration` pytest marker |

## Decisions Made

1. **AgentState as TypedDict(total=False)** — LangGraph passes state as a
   plain dict to node functions. Nodes use `.get()` for optional fields.
   Dataclasses returned by nodes caused `AttributeError: 'AgentState' object
   has no attribute 'get'`. The fix is `TypedDict(total=False)` — all fields
   optional, nodes return only the fields they set, LangGraph merges them.

2. **MagicMock class + AsyncMock ainvoke** — `AsyncMock` as a class
   constructor makes `__init__` async, returning a coroutine instead of an
   instance. Solution: `MagicMock` for the class (synchronous constructor),
   `AsyncMock` only for the `ainvoke` method.

3. **Patch at all 4 import locations** — Each node imports `ChatAnthropic`
   locally. Patching just `langchain_anthropic.ChatAnthropic` doesn't work;
   must patch at each import site: `src.agent.nodes.classify.ChatAnthropic`,
   `src.agent.nodes.verify_llm.ChatAnthropic`,
   `src.agent.nodes.synthesize.ChatAnthropic`,
   `tools.external.triage_urgency.ChatAnthropic`.

4. **System-prompt-based mock routing** — Each graph node uses a distinct
   prompt. The mock LLM inspects the system message content for keywords
   ("classif", "synthe"/"decision support", "urgency", "verif"/"judge") to
   return appropriate mock responses.

## Token Usage

```json
{
  "branch": "test/integration-e2e",
  "model": "claude-opus-4-6",
  "messages": 81,
  "input_tokens": 81,
  "cache_creation_input_tokens": 83537,
  "cache_read_input_tokens": 10067640,
  "output_tokens": 13512,
  "total_tokens": 10164770,
  "estimated_cost_usd": 17.68,
  "cost_breakdown": {
    "input": 0.00,
    "cache_creation": 1.57,
    "cache_read": 15.10,
    "output": 1.01
  }
}
```

## Test Results

- 9 new E2E tests (5 graph + 4 API)
- All 101 tests passing
- Most expensive branch due to iterative debugging:
  - 3 rounds of mock patching fixes
  - TypedDict migration required updating 4 files
  - KeyError fixes for `total=False` TypedDict access patterns

## Errors Encountered

| Error | Root Cause | Fix |
|-------|-----------|-----|
| `AttributeError: 'AgentState' object has no attribute 'get'` | Dataclass not dict-compatible with LangGraph | Converted to `TypedDict(total=False)` |
| `TypeError: Could not resolve authentication method` | Mock not patching at import locations | Patched all 4 import sites |
| `AttributeError: 'coroutine' object has no attribute 'ainvoke'` | `AsyncMock` makes constructor async | Used `MagicMock` for class, `AsyncMock` for method |
| `KeyError: 'blocked'` | TypedDict `total=False` — unset keys missing | Used `.get()` with defaults |

## Open Questions

None — clean merge into master.
