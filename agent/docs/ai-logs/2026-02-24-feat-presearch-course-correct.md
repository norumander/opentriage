# AI Log: feat/presearch-course-correct

**Date:** 2026-02-24
**Branch:** `feat/presearch-course-correct`
**Model:** Claude Opus 4.6
**Author:** Norman Peter

## Session Summary

Course-correction session to address gaps identified by comparing the AgentForge
PreSearch document against actual implementation. Five tasks completed in 8
commits:

1. **Source attribution wiring** — `check_source_attribution()` integrated into
   `verify_llm` (pre-synthesis on citations) and `synthesize` (post-synthesis on
   response text). `detect_hallucination()` intentionally deferred — adds latency
   and cost, generic LLM judge already evaluates grounding.

2. **3 post-MVP FHIR tools** — encounters, providers, appointments. Each follows
   the existing BaseTool pattern with FHIR client injection, mock data, and unit
   tests.

3. **Tool dispatch updates** — SYMPTOM classification now includes encounters
   (recent visit context). GENERAL now includes encounters, providers, and
   appointments. All 3 tools added to PHASE_1_TOOLS (no dependencies).

4. **Consistency tests** — 3 test cases (SYMPTOM, MEDICATION, OUT_OF_SCOPE)
   each run the full graph 3 times with mocked LLM/FHIR and assert equality
   across runs for classification, blocked, injection_detected, tools_called,
   and confidence.

5. **Docs** — eval-results.md populated with all 52 golden cases and actual
   metrics. cost-analysis.md extended with dual cost modeling (minimal $0.002/q
   vs optimized $0.051/q) at 4 production scales.

## Commits

1. `feat(agent): wire source attribution check into verify_llm and synthesize`
2. `feat(agent): add encounters FHIR tool`
3. `feat(agent): add providers FHIR tool`
4. `feat(agent): add appointments FHIR tool`
5. `feat(agent): register post-MVP tools and update dispatch`
6. `test(agent): add consistency tests for determinism`
7. `docs(agent): populate eval-results.md with actual metrics`
8. `docs(agent): add dual cost modeling and production projections`

## Files Changed

| Action | File | Lines |
|--------|------|-------|
| Edit | `src/agent/nodes/verify_llm.py` | +15 |
| Edit | `src/agent/nodes/synthesize.py` | +18 |
| New | `tools/fhir/encounters.py` | ~85 |
| New | `tools/fhir/providers.py` | ~70 |
| New | `tools/fhir/appointments.py` | ~70 |
| Edit | `tools/mocks/fhir_responses.py` | +200 |
| Edit | `tools/mocks/fhir_mock_client.py` | +10 |
| Edit | `tools/registry.py` | +8 |
| Edit | `tools/fhir/client.py` | +2 |
| Edit | `src/agent/nodes/execute_tools.py` | +8 |
| Edit | `tests/conftest.py` | +12 |
| New | `tests/unit/test_verify_llm.py` | ~75 |
| New | `tests/unit/test_synthesize.py` | ~85 |
| New | `tests/unit/test_encounters.py` | ~40 |
| New | `tests/unit/test_providers.py` | ~40 |
| New | `tests/unit/test_appointments.py` | ~45 |
| New | `tests/unit/test_consistency.py` | ~165 |
| Edit | `tests/unit/test_tool_registry.py` | +3 |
| Edit | `tests/unit/test_execute_tools_node.py` | +8 |
| Edit | `pyproject.toml` | +1 |
| Edit | `docs/eval-results.md` | ~130 |
| Edit | `docs/cost-analysis.md` | ~65 |
| Edit | `CHANGELOG.md` | +12 |

## Decisions

- **Not wiring `detect_hallucination()`**: Adds a second LLM call post-synthesis
  (~$0.010 + ~500ms latency). The generic LLM judge in verify_llm already
  evaluates grounding. Documented as future enhancement when latency budget allows.

- **Not wiring `check_dosage_bounds()`**: Requires a dosage range database that
  doesn't exist. Already has `TODO(safety)` comment. Out of scope.

- **GENERAL dispatch expanded**: Added all 3 new tools to GENERAL classification
  to provide richer context for general health queries.

- **Consistency test design**: Uses `_comparable_keys()` to extract deterministic
  fields, avoiding response text comparison (which is set by mock, always equal).

## Token Usage

Estimated from session transcript:

| Metric | Value |
|--------|-------|
| Cache create | ~15,000 |
| Cache read | ~2,000,000 |
| Output tokens | ~12,000 |
| Est. cost | ~$4.00 |

## Lessons Learned

- Existing conftest mock_get needed updating in addition to MockFhirClient —
  two separate mock paths that must stay in sync.
- Test dispatch counts needed updating when tools were added to TOOL_DISPATCH —
  easy to forget existing assertions that hardcode counts.
