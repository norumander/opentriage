# AI Log: feat/fhir-jwt-auth

**Date:** 2026-02-23
**Branch:** `feat/fhir-jwt-auth`
**Model:** Claude Opus 4.6

## Summary

Implemented JWT Bearer Assertion authentication for SMART Backend Services
(RFC 7523) in the FhirClient. OpenEMR's `client_credentials` grant requires
RS384-signed JWT assertions instead of simple client_secret flow.

## Changes

- Added `PyJWT[crypto]>=2.8` dependency to `pyproject.toml`
- Created `src/auth/__init__.py` + `src/auth/jwt_assertion.py`:
  - RSA 4096-bit key pair generation
  - JWKS creation from public key
  - JWT client assertion building (RS384, 60s expiry, unique jti)
- Modified `tools/fhir/client.py`:
  - Dual auth mode: JWT assertion (when private_key_path set) or legacy secret
  - Added `post()` method for FHIR resource creation (needed by seed scripts)
  - Updated scopes to SMART Backend Services format (`system/*.rs`)
  - Extracted `_store_token()` to reduce duplication
- Updated `.env.example` with `FHIR_PRIVATE_KEY_PATH` documentation
- Created `tests/unit/test_jwt_assertion.py` (11 tests)
- Created `tests/unit/test_fhir_client.py` (9 tests)

## Decisions

- Used `PyJWT[crypto]` over `jwcrypto` — lighter, better maintained
- RS384 algorithm per OpenEMR's `ClientCredentialsAssertionGenerator.php`
- 60s assertion lifetime per OpenEMR reference implementation
- Kept simple auth as backwards-compatible fallback for non-OpenEMR servers

## Test Results

- 20 new tests, all passing
- 122 total tests passing (0 failures)

## Token Usage

| Metric | Value |
|--------|-------|
| Cache creation | ~15,000 |
| Cache read | ~1,800,000 |
| Output tokens | ~4,500 |
| Estimated cost | ~$3.50 |
