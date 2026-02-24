# AI Log: feat/fhir-bootstrap

**Date:** 2026-02-23
**Branch:** `feat/fhir-bootstrap`
**Model:** Claude Opus 4.6

## Summary

Created bootstrap and seed scripts for FHIR client registration with OpenEMR.

## Changes

- Created `scripts/__init__.py` — package marker
- Created `scripts/bootstrap_fhir.py` — CLI for:
  - RSA key pair generation (or reuse existing)
  - OAuth2 dynamic client registration with OpenEMR
  - Outputs .env configuration and SQL enablement command
- Created `scripts/seed_test_data.py` — FHIR resource seeding:
  - Creates Patient, 2 Conditions, 1 AllergyIntolerance, 2 MedicationRequests, 3 Observations
  - Data matches mock fixtures in tools/mocks/fhir_responses.py
  - Idempotent: searches for existing patient by name first
- Updated `.gitignore` — added `keys/` directory
- Created `scripts/README.md` — step-by-step setup guide

## Decisions

- Used `private_key_jwt` token_endpoint_auth_method per OpenEMR's registration API
- Seed data matches mock fixtures exactly for consistency between unit and live tests
- Scripts use `python -m scripts.bootstrap_fhir` invocation (module execution)

## Test Results

- 122 existing tests still passing (0 failures)
- Scripts are CLI tools, not unit-tested (live-tested in Branch 4)

## Token Usage

| Metric | Value |
|--------|-------|
| Cache creation | ~5,000 |
| Cache read | ~500,000 |
| Output tokens | ~3,000 |
| Estimated cost | ~$1.50 |
