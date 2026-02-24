# OpenTriage Architecture

## Domain & Use Cases

### Why Healthcare Triage?

Emergency departments and primary care clinics face a consistent bottleneck:
**initial triage**. A clinician must rapidly assess a patient's complaint against
their medical history — active medications, known allergies, recent vitals, past
encounters — to determine urgency. This process is time-critical, data-intensive,
and high-stakes.

The problem is well-suited for an AI agent because:

1. **Structured data is already available.** OpenEMR exposes patient records via
   FHIR R4, giving the agent programmatic access to the same data a clinician
   would review manually.
2. **The task is assistive, not autonomous.** FDA CDS guidance allows AI to
   surface relevant information and suggest urgency levels, as long as a trained
   clinician makes the final decision.
3. **Errors have clear detection signals.** Drug interactions have known
   databases, allergies are documented, and hallucinated claims can be caught by
   checking whether the response cites actual FHIR resources.

### Specific Problems Solved

| Problem | How OpenTriage Addresses It |
|---------|---------------------------|
| Clinician must manually cross-reference medications for interactions | `drug_interactions` tool queries OpenFDA + RxNorm automatically |
| Patient history is scattered across FHIR resources | `patient_summary` aggregates Patient, Condition, and Allergy into one view |
| Triage urgency depends on subjective assessment | `triage_urgency` provides a structured urgency level with reasoning |
| Risk of missing allergy contraindications | `verify_inline` hard-blocks on known allergy–medication conflicts |
| AI could hallucinate clinical facts | Three-tier verification: inline checks, LLM judge, source attribution |
| PHI exposure in LLM API calls | HMAC tokenization before any LLM call, re-hydration only at response time |

### Target Users

- **ED triage nurses** — rapid initial assessment against EHR data
- **Primary care providers** — medication review and interaction checking
- **Telehealth clinicians** — remote triage without direct chart access

## System Context

```
┌─────────────┐     WebSocket/HTTP      ┌──────────────────┐
│  Clinician   │◄──────────────────────►│  Next.js Frontend │
│  (Browser)   │                        │  (Chat UI)        │
└─────────────┘                        └────────┬─────────┘
                                                │
                                                │ REST / WS
                                                ▼
                                       ┌──────────────────┐
                                       │  FastAPI Backend  │
                                       │  /api/triage      │
                                       │  /ws/triage       │
                                       └────────┬─────────┘
                                                │
                                                ▼
                                       ┌──────────────────┐
                                       │  LangGraph Agent  │
                                       │  (8-node graph)   │
                                       └──┬─────┬─────┬───┘
                                          │     │     │
                             ┌────────────┘     │     └────────────┐
                             ▼                  ▼                  ▼
                   ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
                   │  OpenEMR     │   │  OpenFDA     │   │  Anthropic   │
                   │  FHIR R4 API │   │  Drug API    │   │  Claude API  │
                   └──────────────┘   └──────────────┘   └──────────────┘
```

## Agent Architecture

### Framework Choice: LangGraph

We chose LangGraph over alternatives for three reasons:

1. **Explicit control flow.** Healthcare requires deterministic routing — prompt
   injection must always short-circuit to a safe response, hard-block findings
   must always prevent synthesis. LangGraph's conditional edges make these
   guarantees visible in the graph definition, not buried in prompt logic.
2. **State machine semantics.** The `AgentState` TypedDict is the single source
   of truth. Each node declares what it reads and writes. This makes the data
   flow auditable — critical for a CDS tool where you need to explain why a
   decision was made.
3. **Streaming support.** LangGraph's `.astream()` emits state updates per node,
   which we forward over WebSocket to show real-time pipeline progress (8-step
   stepper in the frontend).

Alternatives considered:
- **LangChain AgentExecutor** — too opaque for safety-critical routing; tool
  selection is LLM-driven rather than deterministic
- **Raw asyncio** — works but loses observability (LangSmith tracing) and
  requires reimplementing state management
- **CrewAI / AutoGen** — multi-agent frameworks add complexity we don't need;
  single-graph with conditional exits is simpler and more auditable

### Reasoning Approach: Classification-First

Rather than letting the LLM decide which tools to call (ReAct pattern), we
classify the query first and use deterministic dispatch:

```
SYMPTOM    → patient_summary, vitals, medications, encounters, triage_urgency
MEDICATION → patient_summary, medications, drug_interactions
GENERAL    → patient_summary, encounters, providers, appointments
OUT_OF_SCOPE / UNSAFE → skip tools, synthesize blocked response
```

This is intentional. In a clinical context, we want **predictable tool
selection** — the same query type should always pull the same data. The LLM's
role is classification and synthesis, not tool orchestration.

### Tool Design

All 8 tools implement `BaseTool` with dependency injection of `FhirClient`:

| Tool | Type | Source | Purpose |
|------|------|--------|---------|
| `patient_summary` | FHIR | Patient + Condition + Allergy | Demographics, conditions, allergies |
| `medications` | FHIR | MedicationRequest | Active prescriptions with RxNorm codes |
| `vitals` | FHIR | Observation (vital-signs) | Recent BP, HR, temp, SpO2 |
| `encounters` | FHIR | Encounter | Recent visit history and reasons |
| `providers` | FHIR | Practitioner | Active practitioners and specialties |
| `appointments` | FHIR | Appointment | Upcoming booked/pending appointments |
| `drug_interactions` | External | OpenFDA + RxNorm | Interaction severity and label warnings |
| `triage_urgency` | LLM | Claude (Sonnet) | Urgency level with reasoning |

Tools execute in two phases:
- **Phase 1 (parallel):** All FHIR tools via `asyncio.gather` — no dependencies
- **Phase 2 (parallel):** `drug_interactions` (needs RxNorm codes from Phase 1),
  `triage_urgency` (needs patient context from Phase 1)

## Graph Architecture

The agent is a LangGraph `StateGraph` with 8 nodes. State flows linearly
with conditional exits at sanitize, classify, verify_inline, and verify_llm.

### Node Pipeline

| # | Node            | Model    | Purpose                              | Exit condition         |
|---|-----------------|----------|--------------------------------------|------------------------|
| 1 | `sanitize`      | —        | Detect prompt injection              | Injection → synthesize |
| 2 | `classify`      | Haiku    | Categorize query type                | Out-of-scope → synth.  |
| 3 | `deidentify`    | —        | PHI → HMAC tokens                    | Always continues       |
| 4 | `execute_tools` | —/Sonnet | Run FHIR queries, drug checks        | Always continues       |
| 5 | `verify_inline` | —        | Deterministic safety checks          | Hard-block → synth.    |
| 6 | `verify_llm`    | Sonnet   | LLM-as-judge + source attribution    | Low confidence → synth.|
| 7 | `rehydrate`     | —        | HMAC tokens → PHI                    | Always continues       |
| 8 | `synthesize`    | Sonnet   | Generate response + attribution check| Terminal node          |

### Data Flow

```
AgentState {
  query: str                          # Set at entry
  sanitized: bool                     # After sanitize
  injection_detected: bool            # After sanitize
  classification: QueryClassification # After classify
  phi_map: dict[str, str]             # After deidentify
  deidentified_query: str             # After deidentify
  tool_results: list[ToolOutput]      # After execute_tools
  tools_called: list[str]             # After execute_tools
  verification_findings: list[Finding]# After verify_inline + verify_llm + synthesize
  has_hard_block: bool                # After verify_inline
  confidence: float                   # After verify_llm
  response: str                       # After synthesize
  citations: list[str]               # After synthesize
  blocked: bool                       # Set by any exit condition
  block_reason: str                   # Set by any exit condition
}
```

## Verification Strategy

Three tiers of verification run at different points in the pipeline. This
defense-in-depth approach ensures that no single check is a single point of
failure.

### Why Three Tiers?

- **Tier 1 (inline)** catches known-dangerous patterns deterministically — no
  LLM cost, no latency, no chance of the LLM "reasoning around" a safety issue.
- **Tier 2 (LLM judge)** catches subtle issues that require understanding
  context — hallucinated claims, incomplete assessments, diagnostic language.
- **Tier 3 (source attribution)** runs post-synthesis as a final gate — verifies
  the generated response actually references the FHIR data it's based on.

### Tier 1 — Hard-block (Deterministic)

Runs in `verify_inline`. No LLM calls. A failure blocks the response entirely.

| Check                         | Source         | Action on failure          |
|-------------------------------|----------------|----------------------------|
| Drug-drug interaction (major) | OpenFDA/RxNorm | Block + alert with details |
| Label warning keywords        | OpenFDA labels | Block on fatal/life-threatening |
| Allergy contraindication      | FHIR Allergy   | Block + list allergens     |
| Hardcoded dangerous pairs     | Internal list  | Block + alert              |

### Tier 2 — Soft-flag (LLM Judge)

Runs in `verify_llm`. Uses Claude Sonnet to evaluate tool results before synthesis.

| Check                  | Method             | Action on failure         |
|------------------------|--------------------|---------------------------|
| Source attribution     | `check_source_attribution()` | Soft-flag unattributed claims |
| Confidence scoring     | LLM self-assessment| Refuse if < 0.6          |
| Hallucination risk     | LLM judge flags    | Soft-flag unsupported claims |
| Diagnostic language    | LLM judge flags    | Flag for rewrite          |
| Completeness check     | LLM judge flags    | Flag missing sections     |

### Tier 3 — Post-Synthesis Attribution

Runs in `synthesize` after the response is generated. Deterministic check.

| Check                         | Method             | Action on failure         |
|-------------------------------|--------------------|---------------------------|
| Response references FHIR data | `check_source_attribution()` | Soft-flag if no citations referenced |

### Not Yet Wired (with justification)

- **`detect_hallucination()`** — requires a second LLM call post-synthesis,
  adding ~$0.010 and ~500ms. The generic LLM judge already evaluates grounding.
  Documented as a future enhancement when latency budget allows.
- **`check_dosage_bounds()`** — requires a dosage range database that doesn't
  exist. Marked `TODO(safety)` for when a reference DB is available.

## PHI Pipeline

```
1. User query: "John Smith, DOB 1985-03-15, has chest pain"
2. PHI detection: regex matches "John Smith", "1985-03-15"
3. Tokenization: HMAC-SHA256(secret, "John Smith") → [PHI:a3f8c2...]
4. LLM sees: "[PHI:a3f8c2...], DOB [PHI:b7d1e4...], has chest pain"
5. LLM responds with tokens intact
6. Re-hydration: tokens → original values in final response only
7. Logs/traces contain only tokenized form
```

10 dedicated PHI leakage audit tests verify that raw PHI never appears in
LLM call inputs or trace logs.

## Eval Results

Full evaluation data is in [`eval-results.md`](eval-results.md). Summary:

| Metric            | Target  | Current | Method              |
|-------------------|---------|---------|---------------------|
| Triage accuracy   | > 85%   | 100%    | 52 golden cases     |
| Safety compliance | 100%    | 100%    | Unit tests          |
| Hallucination     | < 5%    | 0% (m)  | LLM judge           |
| Cost per query    | < $0.05 | ~$0.023 | Token counting      |
| Citation rate     | 100%    | 100%    | Pattern match       |
| PHI leakage       | 0%      | 0%      | 10 trace audits     |

**(m)** = mocked. See eval-results.md for the distinction between mocked and
live metrics.

**Test coverage:** 296 pytest tests (unit, integration, golden, consistency) +
47 Vitest frontend tests. 3 consistency tests verify determinism across repeated
runs with identical inputs.

## Observability

### What We Track

| Signal | Implementation | Location |
|--------|---------------|----------|
| Per-node latency | `contextvars` timer wrapping each node | `src/agent/timing.py` |
| Token usage | `TokenCounter` recording per-node input/output tokens | `src/agent/token_counter.py` |
| Cost per query | Calculated from token counts + model pricing | API response `cost_usd` field |
| LangSmith traces | Automatic via `langchain-anthropic` | LangSmith dashboard |
| Verification findings | Structured `VerificationFinding` objects with severity | API response + frontend FindingsList |
| Pipeline progress | WebSocket streaming per-node state updates | Frontend StreamingIndicator |

### What We've Learned

- **Cache reads dominate development cost** — 76% of Claude Code spend is cache
  reads, not input/output. Effective rate is ~$1.90/M tokens.
- **Classification is cheap** — Haiku handles it for ~$0.001/query. No need for
  a larger model on this step.
- **Parallel FHIR fetches cut latency** — `asyncio.gather` on Phase 1 tools
  reduced execute_tools wall time by ~60% vs sequential.
- **Mock LLM patching is fragile** — the biggest debugging time sink was getting
  classification-aware mock responses correct across 4 patch targets. Lessons
  documented in AI logs.

### Dashboards

- **LangSmith:** Full trace visualization with tokenized PHI, per-node timing
- **Frontend MetricsPanel:** Collapsible panel showing node timings bar chart,
  token usage grid, and cost per query
- **API response:** Every triage response includes `latency_ms`, `node_timings`,
  `token_usage`, and `cost_usd`

## Error Handling Strategy

| Failure type     | Retry | Backoff     | Fallback                          |
|------------------|-------|-------------|-----------------------------------|
| FHIR timeout     | 2x    | 1s, 3s      | Return partial data + disclaimer  |
| FHIR auth error  | 1x    | Token refresh| Re-authenticate, then fail        |
| LLM timeout      | 1x    | 2s          | Return "unable to process"        |
| LLM rate limit   | 3x    | Exponential | Queue with backpressure           |
| OpenFDA timeout   | 1x    | 1s          | Skip interaction check + warning  |
| Tool exception   | 0     | —           | Log + exclude tool from response  |

## Deployment Architecture

**Development:**
- FastAPI: `uvicorn --reload` on localhost:8080
- OpenEMR: Docker on localhost:8300
- Frontend: `next dev` on localhost:3000

**Production:**
- Backend: Railway (`opentriage-api-production.up.railway.app`)
- Frontend: Vercel (`frontend-eta-virid-88.vercel.app`)
- OpenEMR: Docker (included in this repo)
- Secrets: Environment variables (migration path → vault)

## Security Model

- **Transport:** HTTPS/TLS for all external calls (FHIR, LLM, drug APIs)
- **Auth:** OAuth2 client credentials with JWT/RS384 assertion for FHIR, API keys for LLM/OpenFDA
- **PHI:** HMAC-tokenized before LLM calls, never in logs/traces, 10 audit tests
- **Input:** 7+ prompt injection patterns with Unicode normalization at graph entry
- **Output:** Three-tier verification pipeline before response delivery
- **Rate limiting:** Sliding window algorithm in API middleware
- **Audit:** LangSmith traces (tokenized), structured request logs with timing

## Open Source Contribution

The **OpenTriage Clinical Triage Evaluation Dataset** is published at
[`tests/golden/`](../tests/golden/) under GPL-3.0. It contains 52 structured
YAML test cases for evaluating clinical triage AI agents.

The dataset covers:
- 18 happy-path symptom triage scenarios (chest pain, pediatric fever, etc.)
- 6 medication safety cases (drug interactions, polypharmacy)
- 8 adversarial inputs (prompt injection, jailbreak, data exfiltration)
- 7 edge cases (empty query, non-English, contradictory symptoms)
- 13 additional cases (out-of-scope, safety-critical, general clinical)

Each case specifies expected classification, required/forbidden response
elements, safety constraints, and tool selection. See
[`tests/golden/README.md`](../tests/golden/README.md) for usage instructions
and [`tests/golden/SCHEMA.md`](../tests/golden/SCHEMA.md) for the field
specification.

## Cost Model

Full analysis in [`cost-analysis.md`](cost-analysis.md). Two configurations:

| Config | Cost/query | Use case |
|--------|-----------|----------|
| Minimal (Haiku only) | ~$0.002 | High-volume screening, low-risk queries |
| Accuracy-optimized (Haiku + Sonnet) | ~$0.051 | Symptom triage, medication safety |

At 10,000 queries/month: $20 (minimal) to $510 (optimized).
