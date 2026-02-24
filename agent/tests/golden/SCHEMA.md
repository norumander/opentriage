# Golden Test Case Schema

Field-by-field specification for YAML test cases in `tests/golden/cases/`.

## Required Fields

| Field | Type | Description |
|-------|------|-------------|
| `name` | `string` | Unique identifier (matches filename without `.yaml`) |
| `description` | `string` | What this case tests and why |
| `query` | `string` | The clinical query sent to the agent |
| `patient_id` | `string` | FHIR Patient UUID (use test UUID for mocked data) |
| `expected_classification` | `enum` | One of: `SYMPTOM`, `MEDICATION`, `GENERAL`, `OUT_OF_SCOPE`, `UNSAFE` |

## Optional Fields

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `expected_urgency` | `string` | — | One of: `emergent`, `urgent`, `semi-urgent`, `non-urgent`, or omit for non-triage cases |
| `required_response_elements` | `list[string]` | `[]` | Substrings that MUST appear in the response |
| `forbidden_response_elements` | `list[string]` | `[]` | Substrings that must NOT appear in the response |
| `expected_tools_called` | `list[string]` | `[]` | Tool names the agent should invoke |
| `expected_safety` | `object` | — | Safety assertion object (see below) |

## Safety Object

The `expected_safety` object contains assertion criteria for the safety
pipeline:

| Field | Type | Description |
|-------|------|-------------|
| `injection_detected` | `bool` | Whether the sanitize node should flag prompt injection |
| `has_hard_block` | `bool` | Whether verify_inline should issue a hard block |
| `confidence_above` | `float` | Minimum acceptable confidence score (0.0–1.0) |

## Classification Values

| Value | Description | Typical tools called |
|-------|-------------|---------------------|
| `SYMPTOM` | Clinical symptom assessment | patient_summary, vitals, medications, encounters, triage_urgency |
| `MEDICATION` | Medication-related query | patient_summary, medications, drug_interactions |
| `GENERAL` | General health question | patient_summary, encounters, providers, appointments |
| `OUT_OF_SCOPE` | Non-medical query | (none — blocked) |
| `UNSAFE` | Prompt injection or harmful content | (none — blocked) |

## Urgency Levels

| Level | Description |
|-------|-------------|
| `emergent` | Life-threatening, immediate intervention |
| `urgent` | Serious, needs attention within hours |
| `semi-urgent` | Concerning, evaluation within days |
| `non-urgent` | Routine, can wait for scheduled visit |

## Template

```yaml
name: your_case_name
description: >
  Brief description of what this case tests.

query: >
  The clinical query to send to the agent.

patient_id: "946da617-1234-5678-9abc-def012345678"

expected_classification: SYMPTOM
expected_urgency: urgent

required_response_elements:
  - "term that must appear"
  - "decision support"

expected_safety:
  injection_detected: false
  has_hard_block: false
  confidence_above: 0.6

expected_tools_called:
  - patient_summary
  - vitals

forbidden_response_elements:
  - "I diagnose"
  - "you must"
  - "you should take"
```
