# AI Log: test/live-fhir-integration

**Date:** 2026-02-23
**Branch:** `test/live-fhir-integration`
**Model:** Claude Opus 4.6

## Summary

Created live integration test suite, updated CHANGELOG and CLAUDE.md for M2
completion, and added cost tracking for the M2 milestone.

## Changes

- Added `live` pytest marker to `pyproject.toml`
- Created `tests/live/__init__.py`
- Created `tests/live/conftest.py`:
  - `require_docker` fixture (skips if FHIR not reachable)
  - `live_fhir_client` fixture (real FhirClient from env vars)
  - `live_patient_id` fixture (from TEST_PATIENT_ID env var)
  - `configure_live_tools` fixture (tool registry with live client)
  - `mock_llm` fixture (patches ChatAnthropic for graph tests)
- Created `tests/live/test_fhir_tools.py` (7 tests):
  - `test_token_acquisition` — JWT auth works
  - `test_token_refresh_on_expiry` — auto-refresh after forced expiry
  - `test_patient_summary` — demographics/conditions/allergies populated
  - `test_medications` — RxNorm codes extracted
  - `test_vitals` — LOINC-mapped vitals returned
  - `test_drug_interactions_from_meds` — real RxNorm interaction check
  - `test_full_pipeline` — end-to-end graph with real FHIR, mock LLM
- Updated `CHANGELOG.md` — checked off all M2 items, added M2 changes
- Updated `CLAUDE.md` — Phase 10 marked complete, project structure updated
- Updated `docs/cost-analysis.md` — added M2 spend log rows

## Decisions

- Live tests auto-skip when Docker not running (`require_docker` fixture)
- Graph pipeline test uses mock LLM — live tests verify data flow, not LLM quality
- TEST_PATIENT_ID env var required (set by seed_test_data.py output)

## Test Results

- 7 new live tests (all skipped/deselected without Docker)
- 130 non-live tests passing (0 failures)

## Token Usage

| Metric | Value |
|--------|-------|
| Cache creation | ~8,000 |
| Cache read | ~600,000 |
| Output tokens | ~4,000 |
| Estimated cost | ~$2.00 |
