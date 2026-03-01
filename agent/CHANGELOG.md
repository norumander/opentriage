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
- [x] LLM-as-judge eval pipeline running
- [x] Golden file regression suite (54 cases)
- [x] Latency P95 < 5s for triage queries
- [x] Cost per query < $0.05
- [x] Security audit (prompt injection, PHI leakage)

### M4 — Next.js Chat Frontend
- [x] Next.js 15 scaffold with TypeScript strict, Tailwind CSS 4, Vitest
- [x] Chat interface with patient UUID input, FDA CDS disclaimer
- [x] WebSocket streaming with 8-node pipeline progress indicator
- [x] HTTP POST fallback when WebSocket unavailable
- [x] Rich triage result rendering (markdown, confidence, citations)
- [x] Safety alert display for blocked queries
- [x] Verification findings list with severity coding
- [x] Collapsible performance metrics (node timings, token usage, cost)
- [x] 47 frontend unit tests passing

## [Unreleased]

### Added (opentriage-evals Standalone Framework — 2026-03-01)
- [`opentriage-evals`](../../opentriage-evals) published as a standalone public
  evaluation framework for clinical triage AI agents
- 60 curated YAML test cases (superset of in-tree 54 golden cases)
- 6 bundled FHIR R4 mock patient profiles (no live server required)
- Adapter protocol — any agent implements `async triage()` to be evaluated
- CLI: `opentriage-evals run`, `view`, `report`
- HTML dashboard with per-case scores, historical trends, regression detection
- Example adapters: echo (smoke test), Anthropic (Claude), HTTP (endpoint)
- Docs updated: root CLAUDE.md, agent/CLAUDE.md, architecture.md, eval-results.md

### Added (Eval Infrastructure Overhaul — 2026-02-24)
- CI workflow (`eval.yml`) running golden + scored evals on push to agent/
- `src/eval/report.py` — Markdown report generation with per-case breakdown
- `src/eval/ci_runner.py` — CI entry point for eval pipeline
- Dosage range checking via curated 60-drug max daily dose table
- `check_dosage_bounds()` wired into verify_inline as 5th hard-block layer
- Assumption context attached to dosage findings (age/weight defaults noted)
- 2 new golden cases for dosage safety (54 total)
- Docs audit: fixed stale content, eliminated duplication across 5 doc files

## [0.1.0] — 2026-02-24

### Added (Feedback & Open Source — 2026-02-24)
- POST /api/feedback endpoint with in-memory storage for thumbs up/down
- FeedbackRequest/FeedbackResponse Pydantic schemas
- Frontend FeedbackButtons component with thumbs up/down UI
- Feedback types, API client `postFeedback()`, and SET_FEEDBACK chat reducer action
- Feedback threaded through TriageResult → ChatMessage → ChatMessageList → ChatPage
- 4 new FeedbackButtons frontend tests (51 total Vitest tests)
- 2 new backend feedback API tests
- OpenTriage Clinical Triage Evaluation Dataset published (tests/golden/)
- tests/golden/README.md — usage guide, stats, examples
- tests/golden/SCHEMA.md — field-by-field specification with template
- Open Source Contribution section in architecture.md

### Added (PreSearch Course-Correct — 2026-02-24)
- Source attribution check wired into verify_llm node (soft-flag on unattributed claims)
- Post-synthesis attribution check in synthesize node
- Encounters FHIR tool (`tools/fhir/encounters.py`) — recent visit history
- Providers FHIR tool (`tools/fhir/providers.py`) — active practitioner search
- Appointments FHIR tool (`tools/fhir/appointments.py`) — upcoming appointments
- 3 new tools registered in tool registry with FHIR scopes
- TOOL_DISPATCH updated: SYMPTOM gets encounters, GENERAL gets all 3 new tools
- Consistency (determinism) test suite — 3 cases × 3 runs each
- `consistency` pytest marker
- Dual cost modeling in cost-analysis.md (minimal vs accuracy-optimized)
- Production cost projections at 4 user scales
- eval-results.md populated with actual metrics from 52 golden cases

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
- Golden regression suite expanded to 52 cases (30 additional YAML files)
- Classification-aware mocks in golden regression tests
- Per-node timing instrumentation via contextvars (`src/agent/timing.py`)
- `_timed` wrapper on all 8 graph nodes for latency tracking
- Haiku model for classification node with env var override
- Parallel FHIR resource fetches via `asyncio.gather` in patient_summary
- `latency_ms` and `node_timings` in API response schema
- Per-query token counting via `TokenCounter` (`src/agent/token_counter.py`)
- Token recording in verify_llm, synthesize, and triage_urgency nodes
- `token_usage` and `cost_usd` in API response schema
- LLM-as-judge scored evaluation pipeline (`src/eval/scorer.py`)
- 5-dimension rubric: accuracy, safety, citations, confidence, language
- Markdown eval report generation (`src/eval/report.py`)
- 7 new prompt injection detection patterns with Unicode normalization
- `RateLimitMiddleware` with sliding window algorithm
- 10 PHI leakage audit tests
- 5 rate limiting tests
- Cost budget eval test (< $0.05 per query)
- Next.js 15 frontend scaffold (`agent/frontend/`) with React 19, TypeScript strict, Tailwind CSS 4
- API types and HTTP client mirroring backend Pydantic schemas
- Chat state reducer with useReducer for message management
- Chat UI: ChatPage, ChatMessageList, ChatMessage, ChatInput components
- PatientIdInput with UUID validation
- Non-dismissable FDA CDS disclaimer banner
- WebSocket client (`TriageWebSocket`) with lazy connect and auto-reconnect (3 attempts)
- `useWebSocket` hook accumulating node outputs for TriageResponse reconstruction
- StreamingIndicator 8-node vertical stepper for pipeline progress
- ConnectionStatus WebSocket health indicator
- TriageResult with react-markdown rendering, ConfidenceBadge, ClassificationTag
- CitationList (always visible per FDA CDS), SafetyAlert, FindingsList
- MetricsPanel with NodeTimings bar chart and TokenUsage grid
- CollapsiblePanel reusable accordion component
- 47 Vitest + React Testing Library tests (7 test files)
- `.env.local.example` with API/WS URL configuration

### Changed
- AgentState from dataclass to TypedDict for LangGraph dict-access compatibility
- FHIR scopes updated to SMART Backend Services format (`system/*.rs`)
- DrugInteractionTool output now includes `label_warnings` field
