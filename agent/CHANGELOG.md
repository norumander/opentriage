# Changelog

All notable changes to OpenTriage will be documented in this file.

Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## Milestone Tracker

### M0 — Project Bootstrap
- [ ] Directory scaffold and pyproject.toml
- [ ] CLAUDE.md with full development context
- [ ] Architecture and tool schema docs
- [ ] Cost analysis and eval framework docs
- [ ] LangGraph agent skeleton (state + graph + nodes)
- [ ] Tool base + FHIR tools + mocks
- [ ] FastAPI backend + verification + PHI module
- [ ] Unit tests + eval framework + golden files

### M1 — Core Agent Loop
- [ ] End-to-end triage query with mocked FHIR
- [ ] Classification accuracy >85% on golden set
- [ ] Hard-block verification passing all safety cases
- [ ] PHI tokenization round-trip verified
- [ ] WebSocket streaming functional

### M2 — FHIR Integration
- [ ] Live FHIR connection to OpenEMR dev instance
- [ ] Patient summary tool with real data
- [ ] Medication and vitals tools functional
- [ ] Drug interaction checking via OpenFDA
- [ ] OAuth2 token refresh working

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
