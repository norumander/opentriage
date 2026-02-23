# Cost Analysis

Token budget tracking and cost projections for OpenTriage.

## Token Budget per Triage Query

Estimated tokens per node (Claude Sonnet 4):

| Node            | Input tokens | Output tokens | Est. cost    |
|-----------------|-------------|---------------|--------------|
| classify        | ~800        | ~100          | $0.003       |
| execute_tools   | —           | —             | $0.000 (API) |
| verify_llm      | ~2,000      | ~300          | $0.008       |
| synthesize      | ~3,000      | ~500          | $0.012       |
| **Total LLM**   | **~5,800**  | **~900**      | **~$0.023**  |

Non-LLM costs per query:
- FHIR API calls (3-5 requests): negligible (self-hosted)
- OpenFDA API: free tier (1,000/day without key, 120K/day with key)
- RxNorm API: free, no key required

**Total estimated cost per query: ~$0.02-0.03**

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

| Date       | Session type | Queries | Input tokens | Output tokens | Cost   | Notes          |
|------------|-------------|---------|-------------|---------------|--------|----------------|
| —          | —           | —       | —           | —             | —      | No data yet    |

## Budget Alerts

- **Warning threshold:** > $0.05 per query average
- **Critical threshold:** > $0.10 per query average
- **Monthly cap (dev):** $50
- **Monthly cap (staging):** $500
