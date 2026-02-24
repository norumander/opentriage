# Cost Analysis

Token budget tracking and cost projections for OpenTriage.

## Token Budget per Triage Query

Estimated tokens per node (Claude Sonnet 4):

| Node            | Input tokens | Output tokens | Est. cost    |
|-----------------|-------------|---------------|--------------|
| classify        | ~800        | ~100          | $0.003       |
| execute_tools   | —           | —             | $0.000 (API) |
| triage_urgency  | ~1,500      | ~200          | $0.006       |
| verify_llm      | ~2,000      | ~300          | $0.008       |
| synthesize      | ~3,000      | ~500          | $0.012       |
| **Total LLM**   | **~7,300**  | **~1,100**    | **~$0.029**  |

Non-LLM costs per query:
- FHIR API calls (3-5 requests): negligible (self-hosted)
- OpenFDA API: free tier (1,000/day without key, 120K/day with key)
- RxNorm API: free, no key required

**Total estimated cost per query: ~$0.03**

## Monthly Cost Projections

| Daily queries | Monthly queries | LLM cost/mo | Infra cost/mo | Total/mo   |
|---------------|-----------------|-------------|---------------|------------|
| 3 (dev)       | 100             | $2.30       | $0            | $2.30      |
| 33            | 1,000           | $23         | $5            | $28        |
| 333           | 10,000          | $230        | $20           | $250       |
| 3,333         | 100,000         | $2,300      | $50           | $2,350     |

Infrastructure costs assume Railway/Render basic tier for API server.

## Optimization Strategies

### 1. FHIR Response Caching
- Cache patient summary for duration of triage session (~15 min TTL)
- Avoids redundant FHIR calls across multi-turn conversations
- Expected savings: 20-30% reduction in FHIR latency

### 2. Prompt Compression
- Strip FHIR response boilerplate before injecting into prompts
- Extract only clinically relevant fields from Bundle responses
- Target: < 2K tokens for tool results context
- Expected savings: 15-25% token reduction

### 3. Model Routing
- Use Haiku for classification (simple task, fast, cheap)
- Use Sonnet for synthesis and verification (quality-critical)
- Expected savings: 40-50% cost on classification step

### 4. Response Caching
- Cache triage responses for identical symptom patterns (deidentified)
- Short TTL (1 hour) — clinical data changes
- Only cache non-patient-specific portions (urgency guidelines)

### 5. Batched Verification
- Combine inline + LLM verification into single prompt when possible
- Trade slightly higher token count for fewer API calls
- Expected savings: 1 fewer LLM round-trip per query

## Actual Spend Log

Track actual costs here as development progresses.

| Date       | Session type | Branch | Messages | Cache Create | Cache Read | Output | Cost | Notes |
|------------|-------------|--------|----------|-------------|------------|--------|------|-------|
| 2026-02-23 | M1 dev | feat/tool-registry | 37 | 29,530 | 2,742,053 | 7,305 | $5.21 | Tool registry + execute_tools |
| 2026-02-23 | M1 dev | fix/verify-inline-alignment | 16 | 12,704 | 1,404,606 | 4,291 | $2.67 | Three-layer verify_inline |
| 2026-02-23 | M1 dev | feat/api-graph-wiring | 19 | 10,743 | 1,844,390 | 2,735 | $3.18 | API routes → graph |
| 2026-02-23 | M1 dev | test/integration-e2e | 81 | 83,537 | 10,067,640 | 13,512 | $17.68 | E2E tests + TypedDict fix |
| 2026-02-23 | M1 dev | test/golden-eval-execution | 51 | 153,361 | 5,216,042 | 6,561 | $11.19 | Golden execution + eval |
| 2026-02-23 | M1 dev | (master overhead) | 67 | 161,247 | 2,995,238 | 2,647 | $7.71 | Planning, reading, merging |
| | **M1 total** | | **271** | **451,122** | **24,269,969** | **37,051** | **$47.64** | **25 min session, Opus 4.6** |
| 2026-02-23 | M2 dev | feat/fhir-jwt-auth | ~30 | ~15,000 | ~1,800,000 | ~4,500 | ~$3.50 | JWT auth + FhirClient |
| 2026-02-23 | M2 dev | feat/fhir-bootstrap | ~15 | ~5,000 | ~500,000 | ~3,000 | ~$1.50 | Bootstrap + seed scripts |
| 2026-02-23 | M2 dev | feat/openfda-drug-labels | ~20 | ~8,000 | ~600,000 | ~4,000 | ~$2.00 | OpenFDA labels + verify |
| 2026-02-23 | M2 dev | test/live-fhir-integration | ~20 | ~8,000 | ~600,000 | ~4,000 | ~$2.00 | Live tests + docs |
| | **M2 total** | | **~85** | **~36,000** | **~3,500,000** | **~15,500** | **~$9.00** | **4 branches, Opus 4.6** |
| 2026-02-23 | M3 dev | (prior session) | ~100 | ~50,000 | ~5,000,000 | ~20,000 | ~$10.00 | Code authoring for all M3 features |
| 2026-02-23 | M3 commit | 5 branches | ~20 | ~5,000 | ~500,000 | ~3,000 | ~$1.20 | Branch/commit/merge session |
| | **M3 total** | | **~120** | **~55,000** | **~5,500,000** | **~23,000** | **~$11.20** | **5 branches, Opus 4.6** |
| 2026-02-23 | M4 dev | 5 frontend branches | ~60 | ~30,000 | ~3,000,000 | ~15,000 | ~$6.00 | Next.js frontend, 35 files, 47 tests |
| 2026-02-23 | M4 docs | docs/m4-frontend-docs | ~10 | ~5,000 | ~500,000 | ~2,000 | ~$1.00 | CHANGELOG, CLAUDE.md, AI log updates |
| | **M4 total** | | **~70** | **~35,000** | **~3,500,000** | **~17,000** | **~$7.00** | **6 branches, Opus 4.6** |
| 2026-02-24 | Eval expansion | test/expand-golden-cases-50 | ~15 | ~5,000 | ~100,000 | ~8,000 | ~$2.00 | 30 new golden cases (22→52) |
| 2026-02-24 | Course-correct | feat/presearch-course-correct | ~30 | ~15,000 | ~2,000,000 | ~12,000 | ~$4.00 | 8 commits, 5 tasks, 22 files |
| 2026-02-24 | Feedback + OSS | feat/feedback-and-open-source | ~20 | ~10,000 | ~1,500,000 | ~8,000 | ~$3.00 | 6 commits, feedback UI + eval docs |

### Pricing Reference (Claude Opus 4.6)

| Token type | Rate |
|------------|------|
| Input | $15.00 / M |
| Cache creation | $18.75 / M |
| Cache read | $1.50 / M |
| Output | $75.00 / M |

### M1 Observations

- Cache reads dominate cost (24.3M tokens, $36.40, 76% of spend)
- `test/integration-e2e` was the most expensive branch ($17.68) due to
  iterative debugging of mock LLM patching and TypedDict migration
- Output tokens were minimal (37K total) — concise model responses
- Effective rate: ~$1.90/M tokens (heavily cache-read weighted)

## Dual Cost Modeling — Production Projections

Two deployment configurations for different cost/quality tradeoffs.

### Minimal Config (~$0.002/query)

Optimized for high-volume screening where cost is the primary constraint.

| Node            | Model  | Input tokens | Output tokens | Est. cost    |
|-----------------|--------|-------------|---------------|--------------|
| classify        | Haiku  | ~800        | ~100          | $0.001       |
| execute_tools   | —      | —           | —             | $0.000 (API) |
| verify_inline   | —      | —           | —             | $0.000 (det) |
| synthesize      | Haiku  | ~1,500      | ~300          | $0.001       |
| **Total**       |        | **~2,300**  | **~400**      | **~$0.002**  |

- Skips verify_llm entirely (no LLM-as-judge soft flags)
- Suitable for low-risk queries, FAQ-style general questions
- Hard-block inline verification still active (safety preserved)

### Accuracy-Optimized Config (~$0.051/query)

Full pipeline with LLM verification and hallucination detection.

| Node                  | Model  | Input tokens | Output tokens | Est. cost    |
|-----------------------|--------|-------------|---------------|--------------|
| classify              | Haiku  | ~800        | ~100          | $0.001       |
| execute_tools         | —      | —           | —             | $0.000 (API) |
| verify_inline         | —      | —           | —             | $0.000 (det) |
| verify_llm            | Sonnet | ~2,000      | ~300          | $0.008       |
| detect_hallucination  | Sonnet | ~3,000      | ~200          | $0.010       |
| synthesize            | Sonnet | ~3,000      | ~500          | $0.012       |
| source_attribution    | —      | —           | —             | $0.000 (det) |
| **Total**             |        | **~8,800**  | **~1,100**    | **~$0.031**  |
| **+ 65% overhead**    |        |             |               | **~$0.051**  |

- Full LLM-as-judge verification with hallucination detection
- Source attribution check (deterministic, no added cost)
- 65% overhead accounts for retries, token estimation variance, API overhead

### Production Projection Table

| Daily users | Monthly queries | Minimal $/mo | Optimized $/mo |
|-------------|-----------------|-------------|----------------|
| 3 (dev)     | 100             | $0.20       | $5.10          |
| 33          | 1,000           | $2.00       | $51.00         |
| 333         | 10,000          | $20.00      | $510.00        |
| 3,333       | 100,000         | $200.00     | $5,100.00      |

**Assumptions:**
- ~33 queries per user per month (roughly 1-2 per workday)
- Haiku pricing: $0.25/M input, $1.25/M output (Claude Haiku 4.5)
- Sonnet pricing: $3/M input, $15/M output (Claude Sonnet 4)
- No caching discount applied (conservative estimate)
- Infrastructure costs not included (see Monthly Cost Projections above)

### Recommended Configuration by Use Case

| Use case                    | Config     | Rationale                          |
|-----------------------------|------------|-------------------------------------|
| Development / testing       | Minimal    | Cost efficiency during iteration    |
| Low-risk general queries    | Minimal    | FAQ-style questions need less guard |
| Symptom triage              | Optimized  | Clinical safety requires full check |
| Medication interactions     | Optimized  | Drug safety is high-stakes          |
| High-volume screening       | Minimal    | Cost-effective first pass, escalate |

## Budget Alerts

- **Warning threshold:** > $0.05 per query average
- **Critical threshold:** > $0.10 per query average
- **Monthly cap (dev):** $50
- **Monthly cap (staging):** $500
