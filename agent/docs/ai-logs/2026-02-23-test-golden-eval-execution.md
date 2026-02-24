# AI Session Log: test/golden-eval-execution

- **Date:** 2026-02-23
- **Branch:** test/golden-eval-execution
- **Author:** Norman Peter + Claude Opus 4.6
- **Model:** claude-opus-4-6
- **Duration:** ~5 minutes (within 25-minute M1 session)

## Summary

Added golden case execution tests that invoke the full graph with mocked
LLM/FHIR, and implemented the classification eval that calls the live LLM.
Updated CHANGELOG.md and CLAUDE.md to mark M1 as complete. Fixed a mock
routing bug where "Urgency Indicator" in synthesis prompts was matching the
urgency keyword before the synthesis keyword.

## Changes Made

| File | Action | Description |
|------|--------|-------------|
| `tests/golden/test_golden_regression.py` | Modified | Added `test_golden_case_execution` with graph invocation |
| `tests/eval/test_triage_accuracy.py` | Modified | Implemented `test_classification_accuracy` with live LLM |
| `tests/integration/conftest.py` | Modified | Fixed mock routing order (synthesis before urgency) |
| `CHANGELOG.md` | Modified | Checked off M0/M1 milestones, added M1 changes |
| `CLAUDE.md` | Modified | Checked Phase 9 |

## Decisions Made

1. **Mock routing order matters** — The synthesis prompt contains
   "## Urgency Indicator" which matched the "urgency" keyword check before
   "synthe"/"decision support". Fix: check "synthe"/"decision support" BEFORE
   "urgency" in the mock routing function. Applied to both golden test conftest
   and integration conftest.

2. **Golden case mock uses `expected_classification`** — Each YAML golden case
   specifies its expected classification. The mock LLM returns that exact value
   for classification prompts, so the graph proceeds through the expected path.
   This tests the graph wiring, not the LLM classification accuracy.

3. **Eval gated by `@pytest.mark.eval`** — Classification accuracy test
   requires `ANTHROPIC_API_KEY`. It's excluded from CI by default and runs
   only when explicitly requested with `pytest -m eval`.

## Token Usage

```json
{
  "branch": "test/golden-eval-execution",
  "model": "claude-opus-4-6",
  "messages": 51,
  "input_tokens": 61,
  "cache_creation_input_tokens": 153361,
  "cache_read_input_tokens": 5216042,
  "output_tokens": 6561,
  "total_tokens": 5376025,
  "estimated_cost_usd": 11.19,
  "cost_breakdown": {
    "input": 0.00,
    "cache_creation": 2.88,
    "cache_read": 7.82,
    "output": 0.49
  }
}
```

## Test Results

- 1 new golden execution test (parametrized over YAML cases)
- 1 new eval test (gated, requires API key)
- All 102 tests passing (2 eval tests deselected)
- Mock routing fix also applied retroactively to integration conftest

## Open Questions

None — clean merge into master. M1 milestone complete.
