# AI Session Log Format

Every feature branch must have a session log before merging.

## File Location

```
docs/ai-logs/YYYY-MM-DD-branch-name.md
```

Example: `docs/ai-logs/2026-02-23-feat-drug-interaction-tool.md`

## Required Sections

### Header

```markdown
# AI Session Log: <branch-name>

- **Date:** YYYY-MM-DD
- **Branch:** <branch-name>
- **Author:** <developer>
- **Model:** <model-id used>
- **Duration:** <approximate session time>
```

### Summary

Brief description of what was accomplished (2-3 sentences).

### Changes Made

List of files created/modified with one-line descriptions.

### Decisions Made

Key architectural or design decisions with rationale.

### Token Usage

```json
{
  "session_id": "uuid",
  "timestamp": "ISO 8601",
  "model": "claude-sonnet-4-20250514",
  "total_input_tokens": 0,
  "total_output_tokens": 0,
  "estimated_cost_usd": 0.00,
  "queries": [
    {
      "purpose": "description of what this call did",
      "input_tokens": 0,
      "output_tokens": 0
    }
  ]
}
```

### Test Results

Summary of test outcomes: new tests added, existing tests affected, coverage.

### Open Questions

Any unresolved items or follow-ups needed.

---

## Per-Query Trace Format (for LangSmith)

Each triage query generates a trace with these fields:

```json
{
  "trace_id": "uuid",
  "timestamp": "ISO 8601",
  "session_id": "uuid (links to conversation)",
  "deidentified_query": "string (PHI tokenized)",
  "classification": "SYMPTOM | MEDICATION | GENERAL | OUT_OF_SCOPE",
  "tools_called": ["patient_summary", "medications"],
  "verification_results": {
    "inline_pass": true,
    "llm_judge_score": 4.2,
    "hard_blocks": [],
    "soft_flags": ["low_confidence_vitals"]
  },
  "urgency_level": "urgent",
  "confidence": 0.85,
  "latency_ms": 2340,
  "tokens": {
    "classify_input": 800,
    "classify_output": 100,
    "verify_input": 2000,
    "verify_output": 300,
    "synthesize_input": 3000,
    "synthesize_output": 500,
    "total": 6700
  },
  "estimated_cost_usd": 0.023
}
```

**WARNING:** Never include raw PHI in traces or logs. All patient data
must be tokenized before logging. The `deidentified_query` field must
contain only HMAC tokens, never names, DOBs, MRNs, or other identifiers.
