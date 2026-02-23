# Pre-research Notes

Structured research informing OpenTriage design decisions.

## Research Questions

### 1. What clinical triage protocols exist for CDS systems?
- **ESI (Emergency Severity Index):** 5-level triage scale (1=resuscitation, 5=non-urgent)
- **Manchester Triage System (MTS):** Flowchart-based, used in UK/EU
- **Canadian Triage and Acuity Scale (CTAS):** 5-level, time-to-physician based
- **Decision:** Use ESI-aligned 4-level system (emergent/urgent/semi-urgent/non-urgent)
  to match US ED workflows. Map to ESI levels 1-2/3/4/5.

### 2. FDA regulatory classification for clinical triage AI?
- **21st Century Cures Act (Section 3060):** CDS software is exempt from FDA
  device regulation if it meets all four criteria:
  1. Not intended to acquire/process/analyze medical images or signals
  2. Intended for display to healthcare professionals
  3. Intended to enable independent review of basis for recommendations
  4. Intended for use by professionals who don't rely solely on the software
- **Decision:** Design all outputs to satisfy these four criteria explicitly.
  Never remove source citations. Never use imperative clinical language.

### 3. How do existing LLM-based triage systems handle safety?
- **Babylon Health / Ada Health:** Symptom checkers with probabilistic triage
- **Google Med-PaLM 2:** Multi-step reasoning with physician alignment scoring
- **Microsoft Nuance DAX:** Ambient clinical documentation (different use case)
- **Common patterns:** Citation-backed responses, confidence thresholds,
  multi-tier verification, human-in-the-loop escalation
- **Decision:** Adopt dual verification (deterministic + LLM judge) with
  hard-block tier for known dangerous interactions.

### 4. HIPAA compliance for LLM-based clinical tools?
- PHI must not be transmitted to third-party LLMs in identifiable form
- Options: on-premise models, PHI tokenization, BAA with LLM provider
- Anthropic offers BAA for Claude API enterprise customers
- **Decision:** Implement PHI tokenization as defense-in-depth regardless
  of BAA status. HMAC-based tokens are reversible only with the secret.

## Competitive Landscape

| Product           | Approach           | LLM?  | FHIR? | Open Source? |
|-------------------|--------------------|-------|-------|--------------|
| Babylon Health    | Probabilistic      | No    | Yes   | No           |
| Ada Health        | Bayesian + rules   | No    | Partial| No          |
| Infermedica       | API-based triage   | No    | No    | No           |
| Glass Health      | LLM + guidelines   | Yes   | No    | No           |
| OpenTriage (ours) | LangGraph + FHIR   | Yes   | Yes   | Yes          |

**Differentiators:** Open source, deep FHIR integration with OpenEMR,
dual-tier verification, PHI tokenization, transparent reasoning.

## Technical Constraints

- **Latency budget:** < 5s P95 for complete triage (LLM calls dominate)
- **Cost budget:** < $0.05 per triage query at scale
- **Context window:** Claude Sonnet handles ~200K tokens but we target < 8K per call
- **FHIR latency:** OpenEMR FHIR responses typically 100-500ms
- **Concurrent users:** Target 10 concurrent triage sessions initially

## Key Findings

1. ESI-aligned 4-level urgency is the right abstraction for US clinical workflows
2. FDA CDS exemption requires explicit citation and non-imperative language
3. PHI tokenization is table-stakes regardless of provider BAA status
4. Dual verification (deterministic + LLM judge) is emerging best practice
5. OpenEMR's FHIR R4 implementation covers all resources we need for MVP
6. Token cost can be controlled through caching FHIR data and prompt compression
