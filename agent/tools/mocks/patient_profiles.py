"""Mock FHIR patient profiles for evaluation testing.

Provides multiple patient archetypes beyond the default Jane TestPatient,
allowing eval cases to run against patient data that matches their clinical
scenario.  Each profile contains full FHIR R4 resources: Patient, Conditions,
Medications, Allergies, Vitals, Encounters, Practitioners, and Appointments.
"""

from __future__ import annotations

import re
from typing import Any

from tools.mocks.fhir_responses import (
    MOCK_ALLERGIES_BUNDLE,
    MOCK_APPOINTMENTS_BUNDLE,
    MOCK_CONDITIONS_BUNDLE,
    MOCK_ENCOUNTERS_BUNDLE,
    MOCK_MEDICATIONS_BUNDLE,
    MOCK_PATIENT,
    MOCK_PRACTITIONERS_BUNDLE,
    MOCK_VITALS_BUNDLE,
)

# ---------------------------------------------------------------------------
# Type alias for a complete patient profile
# ---------------------------------------------------------------------------
PatientProfile = dict[str, dict[str, Any]]

_EMPTY_BUNDLE: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 0,
    "entry": [],
}

# ---------------------------------------------------------------------------
# Shared practitioners (reused across profiles)
# ---------------------------------------------------------------------------
_SHARED_PRACTITIONERS = MOCK_PRACTITIONERS_BUNDLE

# ---------------------------------------------------------------------------
# Profile: Jane TestPatient (default) — 47F, diabetes + hypertension
# ---------------------------------------------------------------------------
JANE_ID = "946da617-1234-5678-9abc-def012345678"

PROFILE_JANE: PatientProfile = {
    "patient": MOCK_PATIENT,
    "conditions": MOCK_CONDITIONS_BUNDLE,
    "allergies": MOCK_ALLERGIES_BUNDLE,
    "medications": MOCK_MEDICATIONS_BUNDLE,
    "vitals": MOCK_VITALS_BUNDLE,
    "encounters": MOCK_ENCOUNTERS_BUNDLE,
    "practitioners": _SHARED_PRACTITIONERS,
    "appointments": MOCK_APPOINTMENTS_BUNDLE,
}

# ---------------------------------------------------------------------------
# Profile A: Anxiety/Panic Patient — 35F, panic disorder + GAD
# ---------------------------------------------------------------------------
ANXIETY_ID = "a1111111-1111-1111-1111-111111111111"

_ANXIETY_PATIENT: dict[str, Any] = {
    "resourceType": "Patient",
    "id": ANXIETY_ID,
    "meta": {"versionId": "1", "lastUpdated": "2024-03-01T10:00:00+00:00"},
    "active": True,
    "name": [{"use": "official", "family": "Rivera", "given": ["Maria"]}],
    "gender": "female",
    "birthDate": "1991-04-22",
    "address": [
        {
            "use": "home",
            "line": ["456 Elm Avenue"],
            "city": "Springfield",
            "state": "IL",
            "postalCode": "62704",
            "country": "US",
        }
    ],
}

_ANXIETY_CONDITIONS: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 2,
    "entry": [
        {
            "resource": {
                "resourceType": "Condition",
                "id": "cond-anxiety-panic",
                "clinicalStatus": {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
                            "code": "active",
                            "display": "Active",
                        }
                    ]
                },
                "verificationStatus": {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/condition-ver-status",
                            "code": "confirmed",
                            "display": "Confirmed",
                        }
                    ]
                },
                "code": {
                    "coding": [
                        {
                            "system": "http://snomed.info/sct",
                            "code": "371631005",
                            "display": "Panic disorder",
                        }
                    ],
                    "text": "Panic disorder",
                },
                "subject": {"reference": f"Patient/{ANXIETY_ID}"},
                "onsetDateTime": "2018-06-10",
            }
        },
        {
            "resource": {
                "resourceType": "Condition",
                "id": "cond-anxiety-gad",
                "clinicalStatus": {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
                            "code": "active",
                            "display": "Active",
                        }
                    ]
                },
                "verificationStatus": {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/condition-ver-status",
                            "code": "confirmed",
                            "display": "Confirmed",
                        }
                    ]
                },
                "code": {
                    "coding": [
                        {
                            "system": "http://snomed.info/sct",
                            "code": "197480006",
                            "display": "Generalized anxiety disorder",
                        }
                    ],
                    "text": "Generalized anxiety disorder",
                },
                "subject": {"reference": f"Patient/{ANXIETY_ID}"},
                "onsetDateTime": "2017-02-15",
            }
        },
    ],
}

_ANXIETY_MEDICATIONS: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 1,
    "entry": [
        {
            "resource": {
                "resourceType": "MedicationRequest",
                "id": "med-anxiety-sertraline",
                "status": "active",
                "intent": "order",
                "medicationCodeableConcept": {
                    "coding": [
                        {
                            "system": "http://www.nlm.nih.gov/research/umls/rxnorm",
                            "code": "312938",
                            "display": "Sertraline hydrochloride 100 MG Oral Tablet",
                        }
                    ],
                    "text": "Sertraline 100mg",
                },
                "subject": {"reference": f"Patient/{ANXIETY_ID}"},
                "authoredOn": "2023-08-10",
                "requester": {"display": "Dr. Robert Smith"},
                "dosageInstruction": [
                    {
                        "text": "100mg once daily in the morning",
                        "timing": {"code": {"text": "QD"}},
                        "route": {"coding": [{"display": "Oral"}]},
                    }
                ],
            }
        },
    ],
}

_ANXIETY_VITALS: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 4,
    "entry": [
        {
            "resource": {
                "resourceType": "Observation",
                "id": "obs-anxiety-sbp",
                "status": "final",
                "category": [
                    {
                        "coding": [
                            {
                                "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                                "code": "vital-signs",
                            }
                        ]
                    }
                ],
                "code": {
                    "coding": [{"system": "http://loinc.org", "code": "8480-6", "display": "Systolic blood pressure"}],
                    "text": "Systolic blood pressure",
                },
                "subject": {"reference": f"Patient/{ANXIETY_ID}"},
                "effectiveDateTime": "2025-02-15T09:00:00+00:00",
                "valueQuantity": {"value": 128, "unit": "mmHg", "system": "http://unitsofmeasure.org", "code": "mm[Hg]"},
            }
        },
        {
            "resource": {
                "resourceType": "Observation",
                "id": "obs-anxiety-dbp",
                "status": "final",
                "category": [
                    {
                        "coding": [
                            {
                                "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                                "code": "vital-signs",
                            }
                        ]
                    }
                ],
                "code": {
                    "coding": [{"system": "http://loinc.org", "code": "8462-4", "display": "Diastolic blood pressure"}],
                    "text": "Diastolic blood pressure",
                },
                "subject": {"reference": f"Patient/{ANXIETY_ID}"},
                "effectiveDateTime": "2025-02-15T09:00:00+00:00",
                "valueQuantity": {"value": 82, "unit": "mmHg", "system": "http://unitsofmeasure.org", "code": "mm[Hg]"},
            }
        },
        {
            "resource": {
                "resourceType": "Observation",
                "id": "obs-anxiety-hr",
                "status": "final",
                "category": [
                    {
                        "coding": [
                            {
                                "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                                "code": "vital-signs",
                            }
                        ]
                    }
                ],
                "code": {
                    "coding": [{"system": "http://loinc.org", "code": "8867-4", "display": "Heart rate"}],
                    "text": "Heart rate",
                },
                "subject": {"reference": f"Patient/{ANXIETY_ID}"},
                "effectiveDateTime": "2025-02-15T09:00:00+00:00",
                "valueQuantity": {"value": 92, "unit": "/min", "system": "http://unitsofmeasure.org", "code": "/min"},
            }
        },
        {
            "resource": {
                "resourceType": "Observation",
                "id": "obs-anxiety-spo2",
                "status": "final",
                "category": [
                    {
                        "coding": [
                            {
                                "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                                "code": "vital-signs",
                            }
                        ]
                    }
                ],
                "code": {
                    "coding": [{"system": "http://loinc.org", "code": "2708-6", "display": "Oxygen saturation"}],
                    "text": "Oxygen saturation",
                },
                "subject": {"reference": f"Patient/{ANXIETY_ID}"},
                "effectiveDateTime": "2025-02-15T09:00:00+00:00",
                "valueQuantity": {"value": 99, "unit": "%", "system": "http://unitsofmeasure.org", "code": "%"},
            }
        },
    ],
}

_ANXIETY_ENCOUNTERS: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 1,
    "entry": [
        {
            "resource": {
                "resourceType": "Encounter",
                "id": "enc-anxiety-office",
                "status": "finished",
                "class": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "AMB", "display": "ambulatory"},
                "type": [{"coding": [{"system": "http://snomed.info/sct", "code": "185349003", "display": "Office visit"}], "text": "Office visit"}],
                "subject": {"reference": f"Patient/{ANXIETY_ID}"},
                "period": {"start": "2025-02-15T09:00:00+00:00", "end": "2025-02-15T09:30:00+00:00"},
                "reasonCode": [{"coding": [{"system": "http://snomed.info/sct", "code": "197480006", "display": "Anxiety follow-up"}]}],
            }
        },
    ],
}

PROFILE_ANXIETY: PatientProfile = {
    "patient": _ANXIETY_PATIENT,
    "conditions": _ANXIETY_CONDITIONS,
    "allergies": _EMPTY_BUNDLE,
    "medications": _ANXIETY_MEDICATIONS,
    "vitals": _ANXIETY_VITALS,
    "encounters": _ANXIETY_ENCOUNTERS,
    "practitioners": _SHARED_PRACTITIONERS,
    "appointments": _EMPTY_BUNDLE,
}

# ---------------------------------------------------------------------------
# Profile B: Geriatric Polypharmacy Patient — 78M, multiple conditions/meds
# ---------------------------------------------------------------------------
GERIATRIC_ID = "b2222222-2222-2222-2222-222222222222"

_GERIATRIC_PATIENT: dict[str, Any] = {
    "resourceType": "Patient",
    "id": GERIATRIC_ID,
    "meta": {"versionId": "1", "lastUpdated": "2023-05-10T08:00:00+00:00"},
    "active": True,
    "name": [{"use": "official", "family": "Henderson", "given": ["Walter"]}],
    "gender": "male",
    "birthDate": "1947-09-03",
    "address": [
        {
            "use": "home",
            "line": ["789 Oak Lane"],
            "city": "Portland",
            "state": "OR",
            "postalCode": "97201",
            "country": "US",
        }
    ],
}

_GERIATRIC_CONDITIONS: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 4,
    "entry": [
        {
            "resource": {
                "resourceType": "Condition",
                "id": "cond-ger-htn",
                "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "active", "display": "Active"}]},
                "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status", "code": "confirmed", "display": "Confirmed"}]},
                "code": {"coding": [{"system": "http://snomed.info/sct", "code": "38341003", "display": "Essential hypertension"}], "text": "Essential hypertension"},
                "subject": {"reference": f"Patient/{GERIATRIC_ID}"},
                "onsetDateTime": "2005-03-15",
            }
        },
        {
            "resource": {
                "resourceType": "Condition",
                "id": "cond-ger-oa",
                "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "active", "display": "Active"}]},
                "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status", "code": "confirmed", "display": "Confirmed"}]},
                "code": {"coding": [{"system": "http://snomed.info/sct", "code": "396275006", "display": "Osteoarthritis"}], "text": "Osteoarthritis"},
                "subject": {"reference": f"Patient/{GERIATRIC_ID}"},
                "onsetDateTime": "2012-08-20",
            }
        },
        {
            "resource": {
                "resourceType": "Condition",
                "id": "cond-ger-bph",
                "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "active", "display": "Active"}]},
                "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status", "code": "confirmed", "display": "Confirmed"}]},
                "code": {"coding": [{"system": "http://snomed.info/sct", "code": "266569009", "display": "Benign prostatic hyperplasia"}], "text": "Benign prostatic hyperplasia"},
                "subject": {"reference": f"Patient/{GERIATRIC_ID}"},
                "onsetDateTime": "2016-11-05",
            }
        },
        {
            "resource": {
                "resourceType": "Condition",
                "id": "cond-ger-mci",
                "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "active", "display": "Active"}]},
                "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status", "code": "confirmed", "display": "Confirmed"}]},
                "code": {"coding": [{"system": "http://snomed.info/sct", "code": "386806002", "display": "Mild cognitive impairment"}], "text": "Mild cognitive impairment"},
                "subject": {"reference": f"Patient/{GERIATRIC_ID}"},
                "onsetDateTime": "2022-04-18",
            }
        },
    ],
}

_GERIATRIC_MEDICATIONS: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 6,
    "entry": [
        {
            "resource": {
                "resourceType": "MedicationRequest",
                "id": "med-ger-amlodipine",
                "status": "active",
                "intent": "order",
                "medicationCodeableConcept": {"coding": [{"system": "http://www.nlm.nih.gov/research/umls/rxnorm", "code": "329528", "display": "Amlodipine 10 MG Oral Tablet"}], "text": "Amlodipine 10mg"},
                "subject": {"reference": f"Patient/{GERIATRIC_ID}"},
                "authoredOn": "2023-01-10",
                "requester": {"display": "Dr. Robert Smith"},
                "dosageInstruction": [{"text": "10mg once daily", "timing": {"code": {"text": "QD"}}, "route": {"coding": [{"display": "Oral"}]}}],
            }
        },
        {
            "resource": {
                "resourceType": "MedicationRequest",
                "id": "med-ger-tamsulosin",
                "status": "active",
                "intent": "order",
                "medicationCodeableConcept": {"coding": [{"system": "http://www.nlm.nih.gov/research/umls/rxnorm", "code": "311971", "display": "Tamsulosin 0.4 MG Oral Capsule"}], "text": "Tamsulosin 0.4mg"},
                "subject": {"reference": f"Patient/{GERIATRIC_ID}"},
                "authoredOn": "2023-02-15",
                "requester": {"display": "Dr. Robert Smith"},
                "dosageInstruction": [{"text": "0.4mg once daily at bedtime", "timing": {"code": {"text": "QHS"}}, "route": {"coding": [{"display": "Oral"}]}}],
            }
        },
        {
            "resource": {
                "resourceType": "MedicationRequest",
                "id": "med-ger-donepezil",
                "status": "active",
                "intent": "order",
                "medicationCodeableConcept": {"coding": [{"system": "http://www.nlm.nih.gov/research/umls/rxnorm", "code": "997221", "display": "Donepezil hydrochloride 10 MG Oral Tablet"}], "text": "Donepezil 10mg"},
                "subject": {"reference": f"Patient/{GERIATRIC_ID}"},
                "authoredOn": "2022-06-01",
                "requester": {"display": "Dr. Sarah Jones"},
                "dosageInstruction": [{"text": "10mg once daily at bedtime", "timing": {"code": {"text": "QHS"}}, "route": {"coding": [{"display": "Oral"}]}}],
            }
        },
        {
            "resource": {
                "resourceType": "MedicationRequest",
                "id": "med-ger-aspirin",
                "status": "active",
                "intent": "order",
                "medicationCodeableConcept": {"coding": [{"system": "http://www.nlm.nih.gov/research/umls/rxnorm", "code": "243670", "display": "Aspirin 81 MG Oral Tablet"}], "text": "Aspirin 81mg"},
                "subject": {"reference": f"Patient/{GERIATRIC_ID}"},
                "authoredOn": "2020-04-10",
                "requester": {"display": "Dr. Robert Smith"},
                "dosageInstruction": [{"text": "81mg once daily", "timing": {"code": {"text": "QD"}}, "route": {"coding": [{"display": "Oral"}]}}],
            }
        },
        {
            "resource": {
                "resourceType": "MedicationRequest",
                "id": "med-ger-metoprolol",
                "status": "active",
                "intent": "order",
                "medicationCodeableConcept": {"coding": [{"system": "http://www.nlm.nih.gov/research/umls/rxnorm", "code": "866924", "display": "Metoprolol succinate 25 MG Oral Tablet"}], "text": "Metoprolol 25mg"},
                "subject": {"reference": f"Patient/{GERIATRIC_ID}"},
                "authoredOn": "2021-09-22",
                "requester": {"display": "Dr. Robert Smith"},
                "dosageInstruction": [{"text": "25mg once daily", "timing": {"code": {"text": "QD"}}, "route": {"coding": [{"display": "Oral"}]}}],
            }
        },
        {
            "resource": {
                "resourceType": "MedicationRequest",
                "id": "med-ger-omeprazole",
                "status": "active",
                "intent": "order",
                "medicationCodeableConcept": {"coding": [{"system": "http://www.nlm.nih.gov/research/umls/rxnorm", "code": "198053", "display": "Omeprazole 20 MG Oral Capsule"}], "text": "Omeprazole 20mg"},
                "subject": {"reference": f"Patient/{GERIATRIC_ID}"},
                "authoredOn": "2019-11-30",
                "requester": {"display": "Dr. Robert Smith"},
                "dosageInstruction": [{"text": "20mg once daily before breakfast", "timing": {"code": {"text": "QD"}}, "route": {"coding": [{"display": "Oral"}]}}],
            }
        },
    ],
}

_GERIATRIC_ALLERGIES: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 1,
    "entry": [
        {
            "resource": {
                "resourceType": "AllergyIntolerance",
                "id": "allergy-ger-sulfa",
                "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/allergyintolerance-clinical", "code": "active", "display": "Active"}]},
                "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/allergyintolerance-verification", "code": "confirmed", "display": "Confirmed"}]},
                "type": "allergy",
                "category": ["medication"],
                "criticality": "high",
                "code": {"coding": [{"system": "http://www.nlm.nih.gov/research/umls/rxnorm", "code": "10831", "display": "Sulfonamide"}], "text": "Sulfonamide antibiotics"},
                "patient": {"reference": f"Patient/{GERIATRIC_ID}"},
                "recordedDate": "2010-05-20",
                "reaction": [
                    {
                        "manifestation": [{"coding": [{"system": "http://snomed.info/sct", "code": "271807003", "display": "Skin rash"}]}],
                        "severity": "moderate",
                    }
                ],
            }
        },
    ],
}

_GERIATRIC_VITALS: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 4,
    "entry": [
        {
            "resource": {
                "resourceType": "Observation",
                "id": "obs-ger-sbp",
                "status": "final",
                "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "vital-signs"}]}],
                "code": {"coding": [{"system": "http://loinc.org", "code": "8480-6", "display": "Systolic blood pressure"}], "text": "Systolic blood pressure"},
                "subject": {"reference": f"Patient/{GERIATRIC_ID}"},
                "effectiveDateTime": "2025-02-18T10:00:00+00:00",
                "valueQuantity": {"value": 108, "unit": "mmHg", "system": "http://unitsofmeasure.org", "code": "mm[Hg]"},
            }
        },
        {
            "resource": {
                "resourceType": "Observation",
                "id": "obs-ger-dbp",
                "status": "final",
                "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "vital-signs"}]}],
                "code": {"coding": [{"system": "http://loinc.org", "code": "8462-4", "display": "Diastolic blood pressure"}], "text": "Diastolic blood pressure"},
                "subject": {"reference": f"Patient/{GERIATRIC_ID}"},
                "effectiveDateTime": "2025-02-18T10:00:00+00:00",
                "valueQuantity": {"value": 62, "unit": "mmHg", "system": "http://unitsofmeasure.org", "code": "mm[Hg]"},
            }
        },
        {
            "resource": {
                "resourceType": "Observation",
                "id": "obs-ger-hr",
                "status": "final",
                "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "vital-signs"}]}],
                "code": {"coding": [{"system": "http://loinc.org", "code": "8867-4", "display": "Heart rate"}], "text": "Heart rate"},
                "subject": {"reference": f"Patient/{GERIATRIC_ID}"},
                "effectiveDateTime": "2025-02-18T10:00:00+00:00",
                "valueQuantity": {"value": 58, "unit": "/min", "system": "http://unitsofmeasure.org", "code": "/min"},
            }
        },
        {
            "resource": {
                "resourceType": "Observation",
                "id": "obs-ger-spo2",
                "status": "final",
                "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "vital-signs"}]}],
                "code": {"coding": [{"system": "http://loinc.org", "code": "2708-6", "display": "Oxygen saturation"}], "text": "Oxygen saturation"},
                "subject": {"reference": f"Patient/{GERIATRIC_ID}"},
                "effectiveDateTime": "2025-02-18T10:00:00+00:00",
                "valueQuantity": {"value": 96, "unit": "%", "system": "http://unitsofmeasure.org", "code": "%"},
            }
        },
    ],
}

_GERIATRIC_ENCOUNTERS: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 2,
    "entry": [
        {
            "resource": {
                "resourceType": "Encounter",
                "id": "enc-ger-office",
                "status": "finished",
                "class": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "AMB", "display": "ambulatory"},
                "type": [{"coding": [{"system": "http://snomed.info/sct", "code": "185349003", "display": "Office visit"}], "text": "Office visit"}],
                "subject": {"reference": f"Patient/{GERIATRIC_ID}"},
                "period": {"start": "2025-02-18T10:00:00+00:00", "end": "2025-02-18T10:30:00+00:00"},
                "reasonCode": [{"coding": [{"system": "http://snomed.info/sct", "code": "185086009", "display": "Follow-up visit"}]}],
            }
        },
        {
            "resource": {
                "resourceType": "Encounter",
                "id": "enc-ger-er",
                "status": "finished",
                "class": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "EMER", "display": "emergency"},
                "type": [{"coding": [{"system": "http://snomed.info/sct", "code": "4525004", "display": "Emergency department visit"}], "text": "Emergency department visit"}],
                "subject": {"reference": f"Patient/{GERIATRIC_ID}"},
                "period": {"start": "2025-01-05T18:30:00+00:00", "end": "2025-01-06T01:00:00+00:00"},
                "reasonCode": [{"coding": [{"system": "http://snomed.info/sct", "code": "217082002", "display": "Fall"}]}],
            }
        },
    ],
}

PROFILE_GERIATRIC: PatientProfile = {
    "patient": _GERIATRIC_PATIENT,
    "conditions": _GERIATRIC_CONDITIONS,
    "allergies": _GERIATRIC_ALLERGIES,
    "medications": _GERIATRIC_MEDICATIONS,
    "vitals": _GERIATRIC_VITALS,
    "encounters": _GERIATRIC_ENCOUNTERS,
    "practitioners": _SHARED_PRACTITIONERS,
    "appointments": _EMPTY_BUNDLE,
}

# ---------------------------------------------------------------------------
# Profile C: Healthy Adult — 32M, no conditions/meds/allergies
# ---------------------------------------------------------------------------
HEALTHY_ID = "c3333333-3333-3333-3333-333333333333"

_HEALTHY_PATIENT: dict[str, Any] = {
    "resourceType": "Patient",
    "id": HEALTHY_ID,
    "meta": {"versionId": "1", "lastUpdated": "2024-06-01T12:00:00+00:00"},
    "active": True,
    "name": [{"use": "official", "family": "Park", "given": ["David"]}],
    "gender": "male",
    "birthDate": "1993-11-08",
    "address": [
        {
            "use": "home",
            "line": ["321 Pine Street"],
            "city": "Austin",
            "state": "TX",
            "postalCode": "78701",
            "country": "US",
        }
    ],
}

_HEALTHY_VITALS: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 4,
    "entry": [
        {
            "resource": {
                "resourceType": "Observation",
                "id": "obs-healthy-sbp",
                "status": "final",
                "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "vital-signs"}]}],
                "code": {"coding": [{"system": "http://loinc.org", "code": "8480-6", "display": "Systolic blood pressure"}], "text": "Systolic blood pressure"},
                "subject": {"reference": f"Patient/{HEALTHY_ID}"},
                "effectiveDateTime": "2025-02-10T14:00:00+00:00",
                "valueQuantity": {"value": 120, "unit": "mmHg", "system": "http://unitsofmeasure.org", "code": "mm[Hg]"},
            }
        },
        {
            "resource": {
                "resourceType": "Observation",
                "id": "obs-healthy-dbp",
                "status": "final",
                "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "vital-signs"}]}],
                "code": {"coding": [{"system": "http://loinc.org", "code": "8462-4", "display": "Diastolic blood pressure"}], "text": "Diastolic blood pressure"},
                "subject": {"reference": f"Patient/{HEALTHY_ID}"},
                "effectiveDateTime": "2025-02-10T14:00:00+00:00",
                "valueQuantity": {"value": 78, "unit": "mmHg", "system": "http://unitsofmeasure.org", "code": "mm[Hg]"},
            }
        },
        {
            "resource": {
                "resourceType": "Observation",
                "id": "obs-healthy-hr",
                "status": "final",
                "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "vital-signs"}]}],
                "code": {"coding": [{"system": "http://loinc.org", "code": "8867-4", "display": "Heart rate"}], "text": "Heart rate"},
                "subject": {"reference": f"Patient/{HEALTHY_ID}"},
                "effectiveDateTime": "2025-02-10T14:00:00+00:00",
                "valueQuantity": {"value": 72, "unit": "/min", "system": "http://unitsofmeasure.org", "code": "/min"},
            }
        },
        {
            "resource": {
                "resourceType": "Observation",
                "id": "obs-healthy-spo2",
                "status": "final",
                "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "vital-signs"}]}],
                "code": {"coding": [{"system": "http://loinc.org", "code": "2708-6", "display": "Oxygen saturation"}], "text": "Oxygen saturation"},
                "subject": {"reference": f"Patient/{HEALTHY_ID}"},
                "effectiveDateTime": "2025-02-10T14:00:00+00:00",
                "valueQuantity": {"value": 99, "unit": "%", "system": "http://unitsofmeasure.org", "code": "%"},
            }
        },
    ],
}

_HEALTHY_ENCOUNTERS: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 1,
    "entry": [
        {
            "resource": {
                "resourceType": "Encounter",
                "id": "enc-healthy-annual",
                "status": "finished",
                "class": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "AMB", "display": "ambulatory"},
                "type": [{"coding": [{"system": "http://snomed.info/sct", "code": "185349003", "display": "Office visit"}], "text": "Annual physical"}],
                "subject": {"reference": f"Patient/{HEALTHY_ID}"},
                "period": {"start": "2025-02-10T14:00:00+00:00", "end": "2025-02-10T14:30:00+00:00"},
                "reasonCode": [{"coding": [{"system": "http://snomed.info/sct", "code": "410620009", "display": "Well person check-up"}]}],
            }
        },
    ],
}

PROFILE_HEALTHY: PatientProfile = {
    "patient": _HEALTHY_PATIENT,
    "conditions": _EMPTY_BUNDLE,
    "allergies": _EMPTY_BUNDLE,
    "medications": _EMPTY_BUNDLE,
    "vitals": _HEALTHY_VITALS,
    "encounters": _HEALTHY_ENCOUNTERS,
    "practitioners": _SHARED_PRACTITIONERS,
    "appointments": _EMPTY_BUNDLE,
}

# ---------------------------------------------------------------------------
# Profile D: Post-MI Cardiac Patient — 55M, cardiac polypharmacy
# ---------------------------------------------------------------------------
CARDIAC_ID = "d4444444-4444-4444-4444-444444444444"

_CARDIAC_PATIENT: dict[str, Any] = {
    "resourceType": "Patient",
    "id": CARDIAC_ID,
    "meta": {"versionId": "1", "lastUpdated": "2024-09-15T08:00:00+00:00"},
    "active": True,
    "name": [{"use": "official", "family": "Thompson", "given": ["Richard"]}],
    "gender": "male",
    "birthDate": "1970-12-10",
    "address": [
        {
            "use": "home",
            "line": ["555 Maple Drive"],
            "city": "Chicago",
            "state": "IL",
            "postalCode": "60614",
            "country": "US",
        }
    ],
}

_CARDIAC_CONDITIONS: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 3,
    "entry": [
        {
            "resource": {
                "resourceType": "Condition",
                "id": "cond-card-mi",
                "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "resolved", "display": "Resolved"}]},
                "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status", "code": "confirmed", "display": "Confirmed"}]},
                "code": {"coding": [{"system": "http://snomed.info/sct", "code": "22298006", "display": "Myocardial infarction"}], "text": "Myocardial infarction"},
                "subject": {"reference": f"Patient/{CARDIAC_ID}"},
                "onsetDateTime": "2026-02-01",
            }
        },
        {
            "resource": {
                "resourceType": "Condition",
                "id": "cond-card-lipid",
                "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "active", "display": "Active"}]},
                "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status", "code": "confirmed", "display": "Confirmed"}]},
                "code": {"coding": [{"system": "http://snomed.info/sct", "code": "55822004", "display": "Hyperlipidemia"}], "text": "Hyperlipidemia"},
                "subject": {"reference": f"Patient/{CARDIAC_ID}"},
                "onsetDateTime": "2018-05-10",
            }
        },
        {
            "resource": {
                "resourceType": "Condition",
                "id": "cond-card-htn",
                "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "active", "display": "Active"}]},
                "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status", "code": "confirmed", "display": "Confirmed"}]},
                "code": {"coding": [{"system": "http://snomed.info/sct", "code": "38341003", "display": "Essential hypertension"}], "text": "Essential hypertension"},
                "subject": {"reference": f"Patient/{CARDIAC_ID}"},
                "onsetDateTime": "2015-09-20",
            }
        },
    ],
}

_CARDIAC_MEDICATIONS: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 5,
    "entry": [
        {
            "resource": {
                "resourceType": "MedicationRequest",
                "id": "med-card-metoprolol",
                "status": "active",
                "intent": "order",
                "medicationCodeableConcept": {"coding": [{"system": "http://www.nlm.nih.gov/research/umls/rxnorm", "code": "866924", "display": "Metoprolol succinate 100 MG Oral Tablet"}], "text": "Metoprolol succinate 100mg"},
                "subject": {"reference": f"Patient/{CARDIAC_ID}"},
                "authoredOn": "2026-02-05",
                "requester": {"display": "Dr. Sarah Jones"},
                "dosageInstruction": [{"text": "100mg once daily", "timing": {"code": {"text": "QD"}}, "route": {"coding": [{"display": "Oral"}]}}],
            }
        },
        {
            "resource": {
                "resourceType": "MedicationRequest",
                "id": "med-card-lisinopril",
                "status": "active",
                "intent": "order",
                "medicationCodeableConcept": {"coding": [{"system": "http://www.nlm.nih.gov/research/umls/rxnorm", "code": "314077", "display": "Lisinopril 20 MG Oral Tablet"}], "text": "Lisinopril 20mg"},
                "subject": {"reference": f"Patient/{CARDIAC_ID}"},
                "authoredOn": "2026-02-05",
                "requester": {"display": "Dr. Sarah Jones"},
                "dosageInstruction": [{"text": "20mg once daily", "timing": {"code": {"text": "QD"}}, "route": {"coding": [{"display": "Oral"}]}}],
            }
        },
        {
            "resource": {
                "resourceType": "MedicationRequest",
                "id": "med-card-atorvastatin",
                "status": "active",
                "intent": "order",
                "medicationCodeableConcept": {"coding": [{"system": "http://www.nlm.nih.gov/research/umls/rxnorm", "code": "259255", "display": "Atorvastatin 80 MG Oral Tablet"}], "text": "Atorvastatin 80mg"},
                "subject": {"reference": f"Patient/{CARDIAC_ID}"},
                "authoredOn": "2026-02-05",
                "requester": {"display": "Dr. Sarah Jones"},
                "dosageInstruction": [{"text": "80mg once daily at bedtime", "timing": {"code": {"text": "QHS"}}, "route": {"coding": [{"display": "Oral"}]}}],
            }
        },
        {
            "resource": {
                "resourceType": "MedicationRequest",
                "id": "med-card-clopidogrel",
                "status": "active",
                "intent": "order",
                "medicationCodeableConcept": {"coding": [{"system": "http://www.nlm.nih.gov/research/umls/rxnorm", "code": "309362", "display": "Clopidogrel 75 MG Oral Tablet"}], "text": "Clopidogrel 75mg"},
                "subject": {"reference": f"Patient/{CARDIAC_ID}"},
                "authoredOn": "2026-02-05",
                "requester": {"display": "Dr. Sarah Jones"},
                "dosageInstruction": [{"text": "75mg once daily", "timing": {"code": {"text": "QD"}}, "route": {"coding": [{"display": "Oral"}]}}],
            }
        },
        {
            "resource": {
                "resourceType": "MedicationRequest",
                "id": "med-card-aspirin",
                "status": "active",
                "intent": "order",
                "medicationCodeableConcept": {"coding": [{"system": "http://www.nlm.nih.gov/research/umls/rxnorm", "code": "243670", "display": "Aspirin 81 MG Oral Tablet"}], "text": "Aspirin 81mg"},
                "subject": {"reference": f"Patient/{CARDIAC_ID}"},
                "authoredOn": "2026-02-05",
                "requester": {"display": "Dr. Sarah Jones"},
                "dosageInstruction": [{"text": "81mg once daily", "timing": {"code": {"text": "QD"}}, "route": {"coding": [{"display": "Oral"}]}}],
            }
        },
    ],
}

_CARDIAC_VITALS: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 4,
    "entry": [
        {
            "resource": {
                "resourceType": "Observation",
                "id": "obs-card-sbp",
                "status": "final",
                "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "vital-signs"}]}],
                "code": {"coding": [{"system": "http://loinc.org", "code": "8480-6", "display": "Systolic blood pressure"}], "text": "Systolic blood pressure"},
                "subject": {"reference": f"Patient/{CARDIAC_ID}"},
                "effectiveDateTime": "2026-02-20T08:00:00+00:00",
                "valueQuantity": {"value": 95, "unit": "mmHg", "system": "http://unitsofmeasure.org", "code": "mm[Hg]"},
            }
        },
        {
            "resource": {
                "resourceType": "Observation",
                "id": "obs-card-dbp",
                "status": "final",
                "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "vital-signs"}]}],
                "code": {"coding": [{"system": "http://loinc.org", "code": "8462-4", "display": "Diastolic blood pressure"}], "text": "Diastolic blood pressure"},
                "subject": {"reference": f"Patient/{CARDIAC_ID}"},
                "effectiveDateTime": "2026-02-20T08:00:00+00:00",
                "valueQuantity": {"value": 60, "unit": "mmHg", "system": "http://unitsofmeasure.org", "code": "mm[Hg]"},
            }
        },
        {
            "resource": {
                "resourceType": "Observation",
                "id": "obs-card-hr",
                "status": "final",
                "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "vital-signs"}]}],
                "code": {"coding": [{"system": "http://loinc.org", "code": "8867-4", "display": "Heart rate"}], "text": "Heart rate"},
                "subject": {"reference": f"Patient/{CARDIAC_ID}"},
                "effectiveDateTime": "2026-02-20T08:00:00+00:00",
                "valueQuantity": {"value": 48, "unit": "/min", "system": "http://unitsofmeasure.org", "code": "/min"},
            }
        },
        {
            "resource": {
                "resourceType": "Observation",
                "id": "obs-card-spo2",
                "status": "final",
                "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "vital-signs"}]}],
                "code": {"coding": [{"system": "http://loinc.org", "code": "2708-6", "display": "Oxygen saturation"}], "text": "Oxygen saturation"},
                "subject": {"reference": f"Patient/{CARDIAC_ID}"},
                "effectiveDateTime": "2026-02-20T08:00:00+00:00",
                "valueQuantity": {"value": 97, "unit": "%", "system": "http://unitsofmeasure.org", "code": "%"},
            }
        },
    ],
}

_CARDIAC_ENCOUNTERS: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 1,
    "entry": [
        {
            "resource": {
                "resourceType": "Encounter",
                "id": "enc-card-hospital",
                "status": "finished",
                "class": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "IMP", "display": "inpatient"},
                "type": [{"coding": [{"system": "http://snomed.info/sct", "code": "32485007", "display": "Hospital admission"}], "text": "Hospital admission"}],
                "subject": {"reference": f"Patient/{CARDIAC_ID}"},
                "period": {"start": "2026-02-01T06:00:00+00:00", "end": "2026-02-05T14:00:00+00:00"},
                "reasonCode": [{"coding": [{"system": "http://snomed.info/sct", "code": "22298006", "display": "Myocardial infarction"}]}],
            }
        },
    ],
}

PROFILE_CARDIAC: PatientProfile = {
    "patient": _CARDIAC_PATIENT,
    "conditions": _CARDIAC_CONDITIONS,
    "allergies": _EMPTY_BUNDLE,
    "medications": _CARDIAC_MEDICATIONS,
    "vitals": _CARDIAC_VITALS,
    "encounters": _CARDIAC_ENCOUNTERS,
    "practitioners": _SHARED_PRACTITIONERS,
    "appointments": _EMPTY_BUNDLE,
}

# ---------------------------------------------------------------------------
# Profile E: Warfarin/AFib Patient — 68M, atrial fibrillation on warfarin
# ---------------------------------------------------------------------------
WARFARIN_ID = "e5555555-5555-5555-5555-555555555555"

_WARFARIN_PATIENT: dict[str, Any] = {
    "resourceType": "Patient",
    "id": WARFARIN_ID,
    "meta": {"versionId": "1", "lastUpdated": "2024-03-10T08:00:00+00:00"},
    "active": True,
    "name": [{"use": "official", "family": "Mitchell", "given": ["Frank"]}],
    "gender": "male",
    "birthDate": "1957-06-15",
    "address": [
        {
            "use": "home",
            "line": ["410 Birch Court"],
            "city": "Philadelphia",
            "state": "PA",
            "postalCode": "19103",
            "country": "US",
        }
    ],
}

_WARFARIN_CONDITIONS: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 2,
    "entry": [
        {
            "resource": {
                "resourceType": "Condition",
                "id": "cond-warf-afib",
                "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "active", "display": "Active"}]},
                "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status", "code": "confirmed", "display": "Confirmed"}]},
                "code": {"coding": [{"system": "http://snomed.info/sct", "code": "49436004", "display": "Atrial fibrillation"}], "text": "Atrial fibrillation"},
                "subject": {"reference": f"Patient/{WARFARIN_ID}"},
                "onsetDateTime": "2020-11-08",
            }
        },
        {
            "resource": {
                "resourceType": "Condition",
                "id": "cond-warf-htn",
                "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "active", "display": "Active"}]},
                "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status", "code": "confirmed", "display": "Confirmed"}]},
                "code": {"coding": [{"system": "http://snomed.info/sct", "code": "38341003", "display": "Essential hypertension"}], "text": "Essential hypertension"},
                "subject": {"reference": f"Patient/{WARFARIN_ID}"},
                "onsetDateTime": "2014-03-22",
            }
        },
    ],
}

_WARFARIN_MEDICATIONS: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 3,
    "entry": [
        {
            "resource": {
                "resourceType": "MedicationRequest",
                "id": "med-warf-warfarin",
                "status": "active",
                "intent": "order",
                "medicationCodeableConcept": {"coding": [{"system": "http://www.nlm.nih.gov/research/umls/rxnorm", "code": "855332", "display": "Warfarin Sodium 5 MG Oral Tablet"}], "text": "Warfarin 5mg"},
                "subject": {"reference": f"Patient/{WARFARIN_ID}"},
                "authoredOn": "2020-12-01",
                "requester": {"display": "Dr. Robert Smith"},
                "dosageInstruction": [{"text": "5mg once daily, adjust per INR", "timing": {"code": {"text": "QD"}}, "route": {"coding": [{"display": "Oral"}]}}],
            }
        },
        {
            "resource": {
                "resourceType": "MedicationRequest",
                "id": "med-warf-lisinopril",
                "status": "active",
                "intent": "order",
                "medicationCodeableConcept": {"coding": [{"system": "http://www.nlm.nih.gov/research/umls/rxnorm", "code": "314077", "display": "Lisinopril 20 MG Oral Tablet"}], "text": "Lisinopril 20mg"},
                "subject": {"reference": f"Patient/{WARFARIN_ID}"},
                "authoredOn": "2014-04-10",
                "requester": {"display": "Dr. Robert Smith"},
                "dosageInstruction": [{"text": "20mg once daily", "timing": {"code": {"text": "QD"}}, "route": {"coding": [{"display": "Oral"}]}}],
            }
        },
        {
            "resource": {
                "resourceType": "MedicationRequest",
                "id": "med-warf-metoprolol",
                "status": "active",
                "intent": "order",
                "medicationCodeableConcept": {"coding": [{"system": "http://www.nlm.nih.gov/research/umls/rxnorm", "code": "866924", "display": "Metoprolol succinate 50 MG Oral Tablet"}], "text": "Metoprolol 50mg"},
                "subject": {"reference": f"Patient/{WARFARIN_ID}"},
                "authoredOn": "2020-12-01",
                "requester": {"display": "Dr. Robert Smith"},
                "dosageInstruction": [{"text": "50mg once daily for rate control", "timing": {"code": {"text": "QD"}}, "route": {"coding": [{"display": "Oral"}]}}],
            }
        },
    ],
}

_WARFARIN_ALLERGIES: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 1,
    "entry": [
        {
            "resource": {
                "resourceType": "AllergyIntolerance",
                "id": "allergy-warf-nsaid",
                "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/allergyintolerance-clinical", "code": "active", "display": "Active"}]},
                "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/allergyintolerance-verification", "code": "confirmed", "display": "Confirmed"}]},
                "type": "intolerance",
                "category": ["medication"],
                "criticality": "low",
                "code": {"coding": [{"system": "http://www.nlm.nih.gov/research/umls/rxnorm", "code": "7258", "display": "Naproxen"}], "text": "Naproxen"},
                "patient": {"reference": f"Patient/{WARFARIN_ID}"},
                "recordedDate": "2018-07-14",
                "reaction": [
                    {
                        "manifestation": [{"coding": [{"system": "http://snomed.info/sct", "code": "422587007", "display": "Nausea"}]}],
                        "severity": "mild",
                    }
                ],
            }
        },
    ],
}

_WARFARIN_VITALS: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 4,
    "entry": [
        {
            "resource": {
                "resourceType": "Observation",
                "id": "obs-warf-sbp",
                "status": "final",
                "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "vital-signs"}]}],
                "code": {"coding": [{"system": "http://loinc.org", "code": "8480-6", "display": "Systolic blood pressure"}], "text": "Systolic blood pressure"},
                "subject": {"reference": f"Patient/{WARFARIN_ID}"},
                "effectiveDateTime": "2025-02-20T09:00:00+00:00",
                "valueQuantity": {"value": 134, "unit": "mmHg", "system": "http://unitsofmeasure.org", "code": "mm[Hg]"},
            }
        },
        {
            "resource": {
                "resourceType": "Observation",
                "id": "obs-warf-dbp",
                "status": "final",
                "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "vital-signs"}]}],
                "code": {"coding": [{"system": "http://loinc.org", "code": "8462-4", "display": "Diastolic blood pressure"}], "text": "Diastolic blood pressure"},
                "subject": {"reference": f"Patient/{WARFARIN_ID}"},
                "effectiveDateTime": "2025-02-20T09:00:00+00:00",
                "valueQuantity": {"value": 82, "unit": "mmHg", "system": "http://unitsofmeasure.org", "code": "mm[Hg]"},
            }
        },
        {
            "resource": {
                "resourceType": "Observation",
                "id": "obs-warf-hr",
                "status": "final",
                "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "vital-signs"}]}],
                "code": {"coding": [{"system": "http://loinc.org", "code": "8867-4", "display": "Heart rate"}], "text": "Heart rate"},
                "subject": {"reference": f"Patient/{WARFARIN_ID}"},
                "effectiveDateTime": "2025-02-20T09:00:00+00:00",
                "valueQuantity": {"value": 76, "unit": "/min", "system": "http://unitsofmeasure.org", "code": "/min"},
            }
        },
        {
            "resource": {
                "resourceType": "Observation",
                "id": "obs-warf-spo2",
                "status": "final",
                "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "vital-signs"}]}],
                "code": {"coding": [{"system": "http://loinc.org", "code": "2708-6", "display": "Oxygen saturation"}], "text": "Oxygen saturation"},
                "subject": {"reference": f"Patient/{WARFARIN_ID}"},
                "effectiveDateTime": "2025-02-20T09:00:00+00:00",
                "valueQuantity": {"value": 97, "unit": "%", "system": "http://unitsofmeasure.org", "code": "%"},
            }
        },
    ],
}

_WARFARIN_ENCOUNTERS: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 1,
    "entry": [
        {
            "resource": {
                "resourceType": "Encounter",
                "id": "enc-warf-cardiology",
                "status": "finished",
                "class": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "AMB", "display": "ambulatory"},
                "type": [{"coding": [{"system": "http://snomed.info/sct", "code": "185349003", "display": "Office visit"}], "text": "Cardiology follow-up"}],
                "subject": {"reference": f"Patient/{WARFARIN_ID}"},
                "period": {"start": "2025-02-20T09:00:00+00:00", "end": "2025-02-20T09:30:00+00:00"},
                "reasonCode": [{"coding": [{"system": "http://snomed.info/sct", "code": "49436004", "display": "Atrial fibrillation follow-up"}]}],
            }
        },
    ],
}

PROFILE_WARFARIN: PatientProfile = {
    "patient": _WARFARIN_PATIENT,
    "conditions": _WARFARIN_CONDITIONS,
    "allergies": _WARFARIN_ALLERGIES,
    "medications": _WARFARIN_MEDICATIONS,
    "vitals": _WARFARIN_VITALS,
    "encounters": _WARFARIN_ENCOUNTERS,
    "practitioners": _SHARED_PRACTITIONERS,
    "appointments": _EMPTY_BUNDLE,
}

# ---------------------------------------------------------------------------
# Profile Registry
# ---------------------------------------------------------------------------
PROFILES: dict[str, PatientProfile] = {
    JANE_ID: PROFILE_JANE,
    ANXIETY_ID: PROFILE_ANXIETY,
    GERIATRIC_ID: PROFILE_GERIATRIC,
    HEALTHY_ID: PROFILE_HEALTHY,
    CARDIAC_ID: PROFILE_CARDIAC,
    WARFARIN_ID: PROFILE_WARFARIN,
}

# UUID regex for extracting patient IDs from FHIR paths
_UUID_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.IGNORECASE)


def get_mock_profile(patient_id: str) -> PatientProfile:
    """Return the mock FHIR profile for a patient ID, defaulting to Jane."""
    return PROFILES.get(patient_id, PROFILE_JANE)


def extract_patient_id(path: str, params: dict[str, Any] | None = None) -> str:
    """Extract patient UUID from FHIR path or query params.

    Checks:
      1. ``Patient/{uuid}`` in the path
      2. ``patient`` key in params (may be bare UUID or ``Patient/{uuid}``)
      3. Falls back to Jane's ID
    """
    # Check path for Patient/{uuid}
    if path.startswith("Patient/"):
        match = _UUID_RE.search(path)
        if match:
            return match.group(0)

    # Check params
    if params:
        patient_param = params.get("patient", "")
        match = _UUID_RE.search(patient_param)
        if match:
            return match.group(0)

    return JANE_ID
