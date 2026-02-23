# OpenTriage Architecture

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

## Graph Architecture

The agent is a LangGraph `StateGraph` with 8 nodes. State flows linearly
with conditional exits at sanitize, classify, verify_inline, and verify_llm.

### Node Pipeline

| # | Node            | Purpose                              | Exit condition         |
|---|-----------------|--------------------------------------|------------------------|
| 1 | `sanitize`      | Detect prompt injection              | Injection → synthesize |
| 2 | `classify`      | Categorize query type                | Out-of-scope → synth.  |
| 3 | `deidentify`    | PHI → HMAC tokens                    | Always continues       |
| 4 | `execute_tools` | Run FHIR queries, drug checks        | Always continues       |
| 5 | `verify_inline` | Deterministic safety checks          | Hard-block → synth.    |
| 6 | `verify_llm`    | LLM-as-judge confidence check        | Low confidence → synth.|
| 7 | `rehydrate`     | HMAC tokens → PHI                    | Always continues       |
| 8 | `synthesize`    | Generate final response + citations  | Terminal node          |

### Data Flow

```
AgentState {
  query: str                          # Set at entry
  sanitized: bool                     # After sanitize
  classification: QueryClassification # After classify
  phi_map: dict[str, str]             # After deidentify
  deidentified_query: str             # After deidentify
  tool_results: list[ToolOutput]      # After execute_tools
  verification_findings: list[Finding]# After verify_inline + verify_llm
  response: str                       # After synthesize
  citations: list[str]               # After synthesize
  confidence: float                   # After verify_llm
  blocked: bool                       # Set by any exit condition
}
```

## Verification Tiers

### Tier 1 — Hard-block (Deterministic)

These checks run without LLM calls. A failure blocks the response entirely.

| Check                         | Source         | Action on failure          |
|-------------------------------|----------------|----------------------------|
| Drug-drug interaction (major) | OpenFDA/RxNorm | Block + alert with details |
| Allergy contraindication      | FHIR Allergy   | Block + list allergens     |
| Dosage out of bounds          | Reference DB   | Block + show safe range    |
| Missing required vitals       | FHIR Obs.      | Flag incomplete data       |

### Tier 2 — Soft-flag (LLM Judge)

These use a second LLM call to evaluate the draft response.

| Check                  | Method             | Action on failure         |
|------------------------|--------------------|---------------------------|
| Hallucination detect   | Source attribution | Flag unsupported claims   |
| Confidence scoring     | Self-assessment    | Refuse if < 0.6          |
| Diagnostic language    | Pattern matching   | Rewrite to remove         |
| Completeness check     | Checklist scoring  | Append missing sections   |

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

**Production (target):**
- Backend: Railway or Docker container
- Frontend: Vercel or static export
- OpenEMR: Existing production instance
- Secrets: Environment variables (→ vault migration path)

## Security Model

- **Transport:** HTTPS/TLS for all external calls (FHIR, LLM, drug APIs)
- **Auth:** OAuth2 client credentials for FHIR, API keys for LLM/OpenFDA
- **PHI:** Tokenized before LLM calls, never in logs/traces
- **Input:** Prompt injection detection at graph entry
- **Output:** Verification pipeline before response delivery
- **Audit:** LangSmith traces (tokenized), request logs with timing
