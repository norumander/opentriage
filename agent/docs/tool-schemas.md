# Tool Schemas

All tools inherit from `BaseTool` and use Pydantic models for I/O validation.

## Base Interface

```python
class ToolInput(BaseModel):
    """Base input — all tools extend this."""
    patient_id: str  # FHIR Patient UUID

class ToolOutput(BaseModel):
    """Base output — all tools return this shape."""
    tool_name: str
    success: bool
    data: dict[str, Any]
    error: str | None = None
    source_references: list[str] = []  # FHIR resource IDs for citation
```

---

## MVP Tools (5)

### 1. PatientSummaryTool

Retrieves demographics, active conditions, and allergy list.

```python
class PatientSummaryInput(ToolInput):
    include_inactive: bool = False

class PatientSummaryOutput(ToolOutput):
    tool_name: str = "patient_summary"
    # data shape:
    # {
    #   "demographics": {
    #     "name": str,
    #     "dob": str (YYYY-MM-DD),
    #     "gender": str,
    #     "mrn": str
    #   },
    #   "conditions": [
    #     {
    #       "code": str (ICD-10/SNOMED),
    #       "display": str,
    #       "status": "active" | "resolved" | "inactive",
    #       "onset_date": str | None,
    #       "fhir_id": str
    #     }
    #   ],
    #   "allergies": [
    #     {
    #       "substance": str,
    #       "reaction": str | None,
    #       "severity": "low" | "high" | "unable-to-assess",
    #       "status": "active" | "inactive",
    #       "fhir_id": str
    #     }
    #   ]
    # }
```

**FHIR queries:**
- `GET /fhir/Patient/{uuid}`
- `GET /fhir/Condition?patient={uuid}&clinical-status=active`
- `GET /fhir/AllergyIntolerance?patient={uuid}`

### 2. MedicationsTool

Retrieves active medication requests with dosage info.

```python
class MedicationsInput(ToolInput):
    status: str = "active"  # active | completed | all

class MedicationsOutput(ToolOutput):
    tool_name: str = "medications"
    # data shape:
    # {
    #   "medications": [
    #     {
    #       "name": str,
    #       "rxnorm_code": str | None,
    #       "dosage": str,
    #       "frequency": str,
    #       "route": str,
    #       "status": str,
    #       "prescriber": str | None,
    #       "date_written": str | None,
    #       "fhir_id": str
    #     }
    #   ]
    # }
```

**FHIR query:**
- `GET /fhir/MedicationRequest?patient={uuid}&status=active`

### 3. VitalsTool

Retrieves vital signs history (most recent or date range).

```python
class VitalsInput(ToolInput):
    count: int = 5  # Number of recent readings
    category: str = "vital-signs"

class VitalsOutput(ToolOutput):
    tool_name: str = "vitals"
    # data shape:
    # {
    #   "vitals": [
    #     {
    #       "date": str (ISO 8601),
    #       "readings": {
    #         "blood_pressure_systolic": float | None,
    #         "blood_pressure_diastolic": float | None,
    #         "heart_rate": float | None,
    #         "respiratory_rate": float | None,
    #         "temperature": float | None,
    #         "oxygen_saturation": float | None,
    #         "weight": float | None,
    #         "height": float | None,
    #         "bmi": float | None
    #       },
    #       "fhir_id": str
    #     }
    #   ]
    # }
```

**FHIR query:**
- `GET /fhir/Observation?patient={uuid}&category=vital-signs&_sort=-date&_count={count}`

**LOINC codes for vitals:**

| Vital              | LOINC    |
|---------------------|----------|
| Systolic BP         | 8480-6   |
| Diastolic BP        | 8462-4   |
| Heart rate          | 8867-4   |
| Respiratory rate    | 9279-1   |
| Body temperature    | 8310-5   |
| Oxygen saturation   | 2708-6   |
| Body weight         | 29463-7  |
| Body height         | 8302-2   |
| BMI                 | 39156-5  |

### 4. DrugInteractionTool

Checks for drug-drug interactions using OpenFDA and RxNorm.

```python
class DrugInteractionInput(BaseModel):
    medications: list[str]  # RxNorm codes or drug names
    patient_id: str | None = None  # Optional: auto-fetch current meds

class DrugInteractionOutput(ToolOutput):
    tool_name: str = "drug_interactions"
    # data shape:
    # {
    #   "interactions": [
    #     {
    #       "drug_a": str,
    #       "drug_b": str,
    #       "severity": "major" | "moderate" | "minor",
    #       "description": str,
    #       "source": "openfda" | "rxnorm",
    #       "management": str | None
    #     }
    #   ],
    #   "has_major_interaction": bool
    # }
```

**External APIs:**
- `GET https://api.fda.gov/drug/event.json?search=patient.drug.openfda.rxcui:{code}`
- `GET https://rxnav.nlm.nih.gov/REST/interaction/list.json?rxcuis={codes}`

### 5. TriageUrgencyTool

LLM-powered urgency classification based on symptoms and patient context.

```python
class TriageUrgencyInput(BaseModel):
    symptoms: str  # Deidentified symptom description
    patient_context: dict[str, Any]  # Age group, conditions, vitals summary
    classification: str  # From classify node

class TriageUrgencyOutput(ToolOutput):
    tool_name: str = "triage_urgency"
    # data shape:
    # {
    #   "urgency_level": "emergent" | "urgent" | "semi-urgent" | "non-urgent",
    #   "reasoning": str,
    #   "recommended_timeframe": str,  # e.g., "Immediate", "Within 1 hour"
    #   "red_flags": list[str],
    #   "confidence": float  # 0.0-1.0
    # }
```

---

## Post-MVP Tools (3) — Stub Schemas

### 6. LabResultsTool

```python
class LabResultsInput(ToolInput):
    loinc_codes: list[str] | None = None
    count: int = 10

class LabResultsOutput(ToolOutput):
    tool_name: str = "lab_results"
    # TODO(feat): Implement after MVP
    # FHIR: GET /fhir/Observation?patient={uuid}&category=laboratory
```

### 7. EncounterHistoryTool

```python
class EncounterHistoryInput(ToolInput):
    count: int = 5
    encounter_type: str | None = None

class EncounterHistoryOutput(ToolOutput):
    tool_name: str = "encounter_history"
    # TODO(feat): Implement after MVP
    # FHIR: GET /fhir/Encounter?patient={uuid}&_sort=-date
```

### 8. ClinicalGuidelineTool

```python
class ClinicalGuidelineInput(BaseModel):
    condition: str
    patient_demographics: dict[str, Any]

class ClinicalGuidelineOutput(ToolOutput):
    tool_name: str = "clinical_guidelines"
    # TODO(feat): Implement after MVP — may use external guideline APIs
```
