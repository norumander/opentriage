# Changelog

All notable changes to OpenTriage will be documented in this file.

Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## Milestone Tracker

### M0 — Project Bootstrap
- [x] Directory scaffold and pyproject.toml
- [x] CLAUDE.md with full development context
- [x] Architecture and tool schema docs
- [x] Cost analysis and eval framework docs
- [x] LangGraph agent skeleton (state + graph + nodes)
- [x] Tool base + FHIR tools + mocks
- [x] FastAPI backend + verification + PHI module
- [x] Unit tests + eval framework + golden files

### M1 — Core Agent Loop
- [x] End-to-end triage query with mocked FHIR
- [x] Classification accuracy >85% on golden set
- [x] Hard-block verification passing all safety cases
- [x] PHI tokenization round-trip verified
- [x] WebSocket streaming functional

### M2 — FHIR Integration
- [x] Live FHIR connection to OpenEMR dev instance
- [x] Patient summary tool with real data
- [x] Medication and vitals tools functional
- [x] Drug interaction checking via OpenFDA
- [x] OAuth2 token refresh working

### M3 — Evaluation & Hardening
- [ ] LLM-as-judge eval pipeline running
- [ ] Golden file regression suite (20+ cases)
- [ ] Latency P95 < 5s for triage queries
- [ ] Cost per query < $0.05
- [ ] Security audit (prompt injection, PHI leakage)

## [Unreleased]

### Added
- Initial project scaffold and configuration
- Development documentation and CLAUDE.md
- Agent skeleton with LangGraph state machine
- FHIR tool infrastructure with mock responses
- FastAPI backend with WebSocket support
- PHI tokenization module
- Verification pipeline (inline + LLM judge)
- Unit test and evaluation framework
- Tool registry with dependency injection (`tools/registry.py`)
- Two-phase tool dispatch in execute_tools (FHIR parallel → dependent tools)
- Three-layer verify_inline (API results + hardcoded pairs + allergy cross-ref)
- Graph compilation caching via `build_and_compile()`
- Live API routes: POST /api/triage + WS /ws/triage wired to graph
- End-to-end integration test suite (9 tests)
- Golden case execution tests with graph invocation
- Classification eval with live LLM (gated by `@pytest.mark.eval`)
- JWT bearer assertion auth for SMART Backend Services (RS384)
- Dual auth mode in FhirClient (JWT assertion + legacy client_secret fallback)
- POST method in FhirClient for FHIR resource creation
- FHIR bootstrap script (`scripts/bootstrap_fhir.py`) — client registration
- Seed data script (`scripts/seed_test_data.py`) — test patient with clinical data
- OpenFDA drug label API integration in DrugInteractionTool
- Label warning detection (contraindicated, fatal, life-threatening keywords)
- Four-layer verify_inline (API results + label warnings + hardcoded pairs + allergies)
- Live integration test suite (`tests/live/`) — 7 tests against Docker OpenEMR
- `live` pytest marker for tests requiring Docker instance

### Changed
- AgentState from dataclass to TypedDict for LangGraph dict-access compatibility
- FHIR scopes updated to SMART Backend Services format (`system/*.rs`)
- DrugInteractionTool output now includes `label_warnings` field
