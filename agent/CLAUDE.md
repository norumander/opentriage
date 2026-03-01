# OpenTriage — Development Context

## 1. Project Overview

OpenTriage is a clinical triage agent embedded in OpenEMR. It assists healthcare
providers by analyzing patient queries against EHR data (via FHIR R4), checking
drug interactions, and producing verified triage recommendations.

**Key framing:**
- This is a **Clinical Decision Support (CDS)** tool under FDA guidance
- It **supports** clinician decisions — it never replaces them
- All outputs include citations, confidence scores, and verification results
- PHI must be tokenized before any LLM call and re-hydrated only at response time

**Target users:** ED triage nurses, primary care providers, telehealth clinicians.

## 2. Project Structure

```
agent/
├── pyproject.toml              # Deps, tool configs (ruff, mypy, pytest)
├── CLAUDE.md                   # THIS FILE — agentic development rules
├── CHANGELOG.md                # Milestone tracker
├── .env.example                # Required environment variables
├── scripts/
│   ├── bootstrap_fhir.py       # FHIR client registration + key management
│   └── seed_test_data.py       # Test data seeding via FHIR API
├── src/
│   ├── auth/
│   │   └── jwt_assertion.py    # RS384 JWT assertion for SMART Backend Services
│   ├── agent/
│   │   ├── state.py            # AgentState dataclass, enums, models
│   │   ├── graph.py            # LangGraph StateGraph wiring
│   │   ├── nodes/              # One file per graph node (8 nodes)
│   │   │   ├── sanitize.py     # Prompt injection detection
│   │   │   ├── classify.py     # Query classification (LLM)
│   │   │   ├── deidentify.py   # PHI tokenization
│   │   │   ├── execute_tools.py# Tool dispatch
│   │   │   ├── verify_inline.py# Hard-block checks
│   │   │   ├── verify_llm.py   # LLM-as-judge soft flags
│   │   │   ├── rehydrate.py    # PHI re-hydration
│   │   │   └── synthesize.py   # Response generation
│   │   └── prompts/            # Prompt templates (string constants only)
│   │       ├── classification.py
│   │       ├── synthesis.py
│   │       └── verification.py
│   ├── api/
│   │   ├── main.py             # FastAPI app factory
│   │   ├── routes.py           # HTTP + WebSocket endpoints
│   │   ├── middleware.py        # Logging, timing, rate limiting
│   │   └── schemas.py          # API request/response models
│   ├── verification/
│   │   ├── inline.py           # Deterministic safety checks
│   │   └── llm_judge.py        # LLM-based verification
│   └── phi/
│       ├── tokenizer.py        # HMAC-based PHI tokenization
│       └── patterns.py         # Regex patterns for PHI detection
├── tools/
│   ├── base.py                 # Abstract BaseTool + ToolInput/ToolOutput
│   ├── fhir/
│   │   ├── client.py           # Async FHIR HTTP client
│   │   ├── patient_summary.py  # Patient + Condition + Allergy
│   │   ├── medications.py      # MedicationRequest queries
│   │   └── vitals.py           # Observation vital-signs
│   ├── external/
│   │   ├── drug_interactions.py# OpenFDA + RxNorm
│   │   └── triage_urgency.py   # LLM urgency classification
│   └── mocks/
│       ├── fhir_responses.py   # FHIR R4 JSON fixtures
│       └── external_responses.py
├── tests/
│   ├── conftest.py             # Shared fixtures
│   ├── unit/                   # Fast, isolated unit tests
│   ├── integration/            # E2E tests with mocked LLM/FHIR
│   ├── live/                   # Live tests against Docker OpenEMR
│   ├── eval/                   # LLM evaluation tests
│   └── golden/                 # Golden file regression tests
│       └── cases/              # YAML test case files
├── docs/
│   ├── architecture.md         # System architecture
│   ├── tool-schemas.md         # Tool I/O definitions
│   ├── openemr-fhir-reference.md
│   ├── presearch.md            # Research notes
│   ├── cost-analysis.md        # Token budget tracking
│   ├── eval-results.md         # Eval metrics and baselines
│   └── ai-logs/                # Per-branch AI session logs
└── frontend/                   # Next.js 15 chat UI
    ├── package.json            # pnpm, Next.js 15, React 19, Tailwind 4
    ├── src/
    │   ├── app/                # App Router (layout, page, globals.css)
    │   ├── components/         # chat/, triage/, metrics/, patient/, shared/
    │   ├── hooks/              # useChat, useTriage, useWebSocket
    │   ├── lib/                # types, api, ws client
    │   └── __tests__/          # Vitest + React Testing Library (47 tests)
    └── vitest.config.ts
```

## 3. Quick Start

```bash
cd agent
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env         # Fill in API keys
pytest                       # Run all tests
```

## 4. Commands

```bash
# Lint and format
ruff check src/ tools/ tests/
ruff format src/ tools/ tests/
ruff check --fix src/ tools/ tests/   # Auto-fix

# Type checking
mypy src/ tools/

# Tests
pytest                          # All tests
pytest tests/unit/              # Unit tests only
pytest -m "not eval and not golden"  # Skip slow tests
pytest -m eval                  # Eval tests (requires API keys)
pytest -m golden                # Golden file regression
pytest --cov=src --cov=tools    # With coverage

# Run server
uvicorn src.api.main:app --reload --port 8080
```

## 5. Tech Stack

| Layer          | Technology          | Version   |
|----------------|---------------------|-----------|
| Agent graph    | LangGraph           | >=0.2     |
| LLM framework | LangChain Core      | >=0.3     |
| LLM provider  | Anthropic (Claude)  | >=0.3     |
| Observability  | LangSmith           | >=0.2     |
| API server     | FastAPI + Uvicorn   | >=0.115   |
| HTTP client    | httpx               | >=0.28    |
| Validation     | Pydantic            | >=2.10    |
| Testing        | pytest + respx      | >=8.3     |
| Linting        | ruff                | >=0.8     |
| Type checking  | mypy (strict)       | >=1.13    |
| Language       | Python              | >=3.12    |

## 6. Agent Graph Flow

```
User Query
    │
    ▼
┌──────────┐    injection     ┌────────────┐
│ sanitize  │───detected────▶│ synthesize   │──▶ blocked response
└──────────┘                  └────────────┘
    │ clean                         ▲
    ▼                               │
┌──────────┐    out-of-scope       │
│ classify  │──────────────────────┘
└──────────┘
    │ in-scope
    ▼
┌──────────────┐
│ deidentify   │  PHI → tokens
└──────────────┘
    │
    ▼
┌────────────────┐
│ execute_tools   │  FHIR queries, drug checks
└────────────────┘
    │
    ▼
┌────────────────┐    hard-block    ┌────────────┐
│ verify_inline   │────────────────▶│ synthesize   │──▶ safety alert
└────────────────┘                  └────────────┘
    │ pass                                ▲
    ▼                                     │
┌──────────────┐    low-confidence       │
│ verify_llm    │────────────────────────┘
└──────────────┘
    │ pass
    ▼
┌──────────────┐
│ rehydrate     │  tokens → PHI
└──────────────┘
    │
    ▼
┌──────────────┐
│ synthesize    │──▶ triage response with citations
└──────────────┘
```

## 7. Safety Rules (MANDATORY)

These rules are **non-negotiable**. Every agent session must enforce them.

### FDA CDS Four Criteria
1. **Not intended to replace clinical judgment** — always frame as "decision support"
2. **Intended for trained healthcare professionals** — not direct-to-patient
3. **Allows independent review** — show sources, confidence, reasoning
4. **Clinician is final decision-maker** — never use imperative language ("you must")

### Hard Rules
- **Never diagnose.** Use "consistent with", "consider", "suggests evaluation for"
- **Never prescribe.** Use "current medications include", "interaction flagged between"
- **PHI tokenization is mandatory** before any LLM API call
- **Hard-block on known dangerous interactions** — no soft flag, immediate alert
- **Prompt injection detected = full stop** — return safe error, log the attempt
- **All recommendations require source attribution** — FHIR resource ID or reference
- **Confidence < 0.6 = refuse to triage** — escalate to human review

### PHI Pipeline
1. Detect PHI patterns (names, DOB, MRN, SSN, addresses, phone)
2. Replace with HMAC tokens: `[PHI:a3f8...]`
3. Send tokenized query to LLM
4. Re-hydrate tokens in final response only
5. Never log or trace raw PHI

## 8. FHIR Integration

**Base URL (dev):** `https://localhost:9300/apis/default/fhir` (HTTPS port; see `.env.example`)
**Auth:** OAuth2 client credentials flow
**Key resources:** Patient, Condition, AllergyIntolerance, MedicationRequest, Observation

Required scopes: `openid`, `fhirUser`, `patient/*.read`

See `docs/openemr-fhir-reference.md` for complete endpoint reference.

## 9. Development Rules

### File Size Policy
- **Maximum 300 lines per file.** Split when approaching this limit.
- One node, one tool, one prompt per file.
- Prompts live in `src/agent/prompts/` as string constants, never inline in logic.

### Branch Strategy
- **Every feature or fix gets its own branch.** Never commit directly to master.
- Branch from `master` at the start of each task: `git checkout -b feat/description`
- Naming: `feat/`, `fix/`, `refactor/`, `test/`, `docs/` prefixes
- **Prompt the user to merge** when a feature branch is complete and all checks
  pass (ruff, mypy, pytest). Suggest the merge command.
- After merge, delete the feature branch locally and return to `master`.

### Commit Convention
- Follow [Conventional Commits](https://www.conventionalcommits.org/)
- Scope: `agent` (e.g., `feat(agent): add drug interaction tool`)
- **One logical unit per commit** — 2-5 tightly-coupled files
- Never mix unrelated concerns in a single commit

### TDD Strategy
- Write tests **FIRST** for all safety-critical code:
  - Verification logic (inline + LLM judge)
  - PHI tokenization and re-hydration
  - Drug interaction checking
  - Prompt injection detection
- Tests must be **meaningful** — no trivial assertions like `assert True`
- Test modifications require justification in commit message

### Pre-commit Checklist
Before every commit, verify:
1. `ruff check src/ tools/ tests/` — no lint errors
2. `ruff format --check src/ tools/ tests/` — formatting clean
3. `mypy src/ tools/` — no type errors
4. `pytest -x` — all tests pass
5. No `.env` files staged (`git diff --cached --name-only | grep -v example`)
6. No PHI in diffs (`git diff --cached | grep -iE "SSN|DOB|MRN"` returns empty)
7. **AI log updated** — see §10 (token usage, cost, session summary)

### Structured TODOs
Use format: `TODO(category): description`
- `TODO(safety):` — safety-critical items, highest priority
- `TODO(perf):` — performance optimization
- `TODO(ux):` — user experience improvement
- `TODO(refactor):` — code quality improvement
- `TODO(test):` — test coverage gaps

### Error Budget
- **Safety failures:** Zero tolerance. Any safety test failure blocks merge.
- **UX failures:** Tolerate degraded responses (longer latency, less detail).
- **Tool failures:** Retry with backoff, then graceful degradation.

### Context Window Awareness
- Keep files small and focused so an agent editing one concern loads ~100 lines
- Prompts in separate files, not embedded in node logic
- One concern per module — classification logic shouldn't know about PHI

## 10. AI Log Automation (MANDATORY per commit)

AI session logging is **required for every commit**, not just merges. Token
usage data is lost if not captured at commit time.

### Per-Commit Requirements

Before every `git commit`, the committing agent **must**:

1. **Create or update** `docs/ai-logs/YYYY-MM-DD-branch-name.md`:
   - Session summary, changes made, decisions, errors encountered
   - **Lessons learned** — when a fix required multiple attempts, log what
     was tried, what failed, what ultimately worked, and why. This builds
     a searchable knowledge base for future debugging.
   - **Token usage** — extract from the conversation transcript at
     `~/.claude/projects/<project-hash>/<session-id>.jsonl`
     (parse `message.usage` fields: `input_tokens`,
     `cache_creation_input_tokens`, `cache_read_input_tokens`,
     `output_tokens`)
   - Calculate cost using current model pricing (see `docs/cost-analysis.md`)
   - If multiple commits on the same branch/day, append to the existing log
2. **Update** `docs/cost-analysis.md` — add a row to the Actual Spend Log

### Per-Branch Requirements (before merge)

3. **Update** `CHANGELOG.md` with changes
4. **Update** this file's "Current Status" section if milestones changed

### Token Extraction

The Claude Code transcript stores per-message token counts. To extract:
```bash
# Sum tokens for current branch from transcript JSONL
grep '"gitBranch":"<branch>"' <transcript>.jsonl | \
  python -c "import sys,json; msgs=[json.loads(l) for l in sys.stdin]; \
  u=[m['message']['usage'] for m in msgs if 'usage' in m.get('message',{})]; \
  print(f'cache_create={sum(x.get(\"cache_creation_input_tokens\",0) for x in u)}'); \
  print(f'cache_read={sum(x.get(\"cache_read_input_tokens\",0) for x in u)}'); \
  print(f'output={sum(x.get(\"output_tokens\",0) for x in u)}')"
```

### Why This Matters

- Token usage cannot be reconstructed after a session ends
- Cost tracking is required for budget alerts and optimization decisions
- AI logs provide audit trail for safety-critical code changes

## 11. OpenTriage Evals (Standalone)

The [`opentriage-evals`](../../opentriage-evals) sibling repository provides a
standalone, public evaluation harness for any clinical triage agent. It is
separate from this repo so external teams can evaluate their own agents without
an OpenEMR dependency.

**Key differences from in-tree evals:**

| Aspect | In-tree (`tests/eval/`, `tests/golden/`) | opentriage-evals |
|--------|------------------------------------------|------------------|
| Scope | Tests *this* agent's pipeline | Tests *any* adapter via Protocol |
| FHIR data | Mocked or live OpenEMR | 6 bundled mock patient profiles |
| Test cases | 54 golden YAML | 60 curated YAML (superset) |
| Entry point | `pytest -m eval` / `pytest -m golden` | `opentriage-evals run <adapter>` |
| Dashboard | Frontend `/eval` route | `opentriage-evals view` (standalone HTML) |
| CI | `.github/workflows/agent-tests.yml` | Own CI in opentriage-evals repo |

**Writing an adapter** for opentriage-evals:

```python
class MyAdapter:
    async def triage(self, ctx: PatientContext) -> TriageResult:
        # ctx provides: case_name, query, patient_id, fhir_data, metadata
        # Return: response text, tools called, latency, cost
```

See the [opentriage-evals docs](../../opentriage-evals/docs/writing-adapters.md)
for details on the adapter protocol and example implementations.

## 12. Migration Paths

Documented future migrations (do not implement prematurely):
- **Checkpointing:** LangGraph memory → PostgreSQL persistence
- **LLM routing:** LangChain → LiteLLM for multi-provider
- **Secrets:** env vars → HashiCorp Vault / AWS Secrets Manager
- **Multi-agent:** Single graph → supervisor + specialist agents
- **Frontend:** Next.js chat UI → embedded OpenEMR widget

## 13. Current Status

Build priority (M0 bootstrap):
- [x] Phase 1: Directory scaffold and project config
- [x] Phase 2: CLAUDE.md with development context
- [x] Phase 3: Architecture and tool schema docs
- [x] Phase 4: Cost analysis, eval, and presearch docs
- [x] Phase 5: Agent state and graph skeleton
- [x] Phase 6: Tool base and FHIR tools
- [x] Phase 7: API backend, verification, PHI module
- [x] Phase 8: Unit tests and eval framework
- [x] Phase 9: End-to-end integration (M1)
- [x] Phase 10: Live FHIR connection (M2)
- [x] Phase 11: Evaluation & hardening (M3)
- [x] Phase 12: Next.js chat frontend (M4)
