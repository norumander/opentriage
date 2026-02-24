# AI Session Log: M3 Commit & Merge

- **Date:** 2026-02-23
- **Branches:** test/golden-cases-expansion, perf/latency-optimization, test/security-audit, perf/cost-tracking, test/eval-pipeline
- **Author:** Norman Peter + Claude Opus 4.6
- **Model:** claude-opus-4-6
- **Duration:** ~10 min

## Summary

Organized all M3 (Evaluation & Hardening) code into 5 feature branches,
committed each with proper conventional commit messages, pushed to fork
remote, and merged back to master in dependency order: 1 (golden cases)
-> 3 (latency) -> 5 (security) -> 4 (cost) -> 2 (eval pipeline).

This was a commit-only session — all code was written in a prior session.
The challenge was splitting shared files (`schemas.py`, `routes.py`) across
branches 3 (timing fields) and 4 (cost fields) with clean, additive diffs.

## Strategy

1. Created a temp backup branch with all 45 changed files committed
2. Returned to clean master
3. For each branch (in merge order), restored relevant files from backup
4. For shared files, created intermediate versions (timing-only for Branch 3)
5. After each commit, pushed to fork and fast-forward merged to master
6. Branch 4's checkout of shared files naturally showed only cost additions

## Changes Made

### Branch 1: test/golden-cases-expansion (22 files)
- `tests/golden/cases/*.yaml` — 21 new golden test cases
- `tests/golden/test_golden_regression.py` — classification-aware mocks

### Branch 3: perf/latency-optimization (7 files)
- `src/agent/nodes/classify.py` — Haiku model + env var override
- `tools/fhir/patient_summary.py` — asyncio.gather parallelization
- `src/agent/timing.py` — new contextvars per-node timing
- `src/agent/graph.py` — _timed wrapper on all 8 nodes
- `src/api/schemas.py` — latency_ms, node_timings fields
- `src/api/routes.py` — timing instrumentation
- `tests/unit/test_timing.py` — new timing tests

### Branch 5: test/security-audit (5 files)
- `src/agent/nodes/sanitize.py` — 7 new injection patterns + Unicode norm
- `src/api/middleware.py` — RateLimitMiddleware + sliding window
- `tests/unit/test_sanitize.py` — expanded patterns + false-positive tests
- `tests/unit/test_phi_leakage.py` — new 10 PHI audit tests
- `tests/unit/test_rate_limiting.py` — new 5 rate limiting tests

### Branch 4: perf/cost-tracking (8 files)
- `src/agent/token_counter.py` — new TokenCounter with contextvars
- `src/agent/nodes/verify_llm.py` — token recording
- `src/agent/nodes/synthesize.py` — token recording
- `tools/external/triage_urgency.py` — token recording
- `src/api/schemas.py` — token_usage, cost_usd fields (additive)
- `src/api/routes.py` — cost instrumentation (additive)
- `tests/unit/test_token_counter.py` — new token counter tests
- `tests/eval/test_cost_budget.py` — new cost budget eval

### Branch 2: test/eval-pipeline (5 files)
- `src/eval/__init__.py` — new package
- `src/eval/scorer.py` — LLM-as-judge 5-dimension rubric
- `src/eval/report.py` — markdown report generation
- `tests/eval/test_scored_eval.py` — new scored eval tests
- `tests/eval/conftest.py` — updated fixtures

### Post-merge docs
- `CHANGELOG.md` — checked off M3 items, added all new entries
- `CLAUDE.md` — added Phase 11 to Current Status

## Decisions Made

1. **Merge order 1->3->5->4->2** chosen to handle shared file dependencies:
   Branch 3 adds timing fields to schemas/routes, Branch 4 adds cost on top.
2. **Intermediate file versions** created manually for Branch 3's schemas.py
   and routes.py to contain only timing fields (not cost fields).
3. **Fast-forward merges** used for clean linear history (each branch had
   exactly one commit beyond the merge base).
4. **Temp backup branch** used as a restore point; force-deleted after all
   content verified on master.

## Test Results

Post-merge verification:
- `ruff check` — All checks passed
- `ruff format --check` — 80 files already formatted
- `mypy src/ tools/` — no issues in 49 source files
- `pytest -x -m "not eval and not live"` — **214 passed**, 11 deselected

## Token Usage

This session was primarily git operations (branch, checkout, commit, merge,
push) with minimal code generation (only intermediate versions of 2 files).

## Open Questions

- `docs/eval-results.md` baseline row needs populating after a live eval run
- Remote branches on `fork` may need cleanup after PR review
