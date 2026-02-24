# AI Session Log: feat/api-graph-wiring

- **Date:** 2026-02-23
- **Branch:** feat/api-graph-wiring
- **Author:** Norman Peter + Claude Opus 4.6
- **Model:** claude-opus-4-6
- **Duration:** ~3 minutes (within 25-minute M1 session)

## Summary

Wired the FastAPI routes to the LangGraph graph. POST `/api/triage` invokes
the full graph synchronously. WS `/ws/triage` streams per-node updates via
`graph.astream()`. Added graph compilation caching to avoid rebuilding on
every request.

## Changes Made

| File | Action | Description |
|------|--------|-------------|
| `src/agent/graph.py` | Modified | Added `build_and_compile()` with module-level cache, `reset_compiled_graph()` |
| `src/api/routes.py` | Rewritten | POST invokes `graph.ainvoke()`, WS uses `graph.astream()`, `_state_to_response()` helper |

## Decisions Made

1. **Graph compilation caching** — `build_and_compile()` stores a
   module-level `_compiled_graph` singleton. Compiling the StateGraph is
   expensive; caching avoids doing it per-request. `reset_compiled_graph()`
   exists for test isolation.

2. **`_state_to_response()` helper** — Maps the TypedDict graph state to
   Pydantic `TriageResponse`, handling StrEnum serialization and missing
   optional fields with `.get()` defaults.

3. **`stream_mode="updates"`** — WS streams per-node state deltas rather
   than full state snapshots. This minimizes payload size and lets the
   frontend show node-by-node progress.

## Token Usage

```json
{
  "branch": "feat/api-graph-wiring",
  "model": "claude-opus-4-6",
  "messages": 19,
  "input_tokens": 19,
  "cache_creation_input_tokens": 10743,
  "cache_read_input_tokens": 1844390,
  "output_tokens": 2735,
  "total_tokens": 1857887,
  "estimated_cost_usd": 3.18,
  "cost_breakdown": {
    "input": 0.00,
    "cache_creation": 0.20,
    "cache_read": 2.77,
    "output": 0.21
  }
}
```

## Test Results

- No new tests in this branch (E2E tests deferred to branch 4)
- All 91 existing tests still passing
- Lint fixes: SIM108 ternary conversion

## Open Questions

None — clean merge into master.
