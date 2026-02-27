"""Realistic FHIR R4 JSON fixtures matching OpenEMR's output format.

Use these for testing without a live FHIR server. All patient data
is synthetic — no real PHI.  Fixtures mirror the structure returned by
OpenEMR 7.x FHIR endpoints (UUIDs, meta timestamps, identifier arrays,
text narratives, US Core profiles).
"""

from __future__ import annotations

from typing import Any

# ---------------------------------------------------------------------------
# Patient: Jane TestPatient — 47 F, Anytown MA
# ---------------------------------------------------------------------------
MOCK_PATIENT: dict[str, Any] = {
    "resourceType": "Patient",
    "id": "946da617-1234-5678-9abc-def012345678",
    "meta": {
        "versionId": "1",
        "lastUpdated": "2024-01-10T14:22:31+00:00",
    },
    "identifier": [
        {
            "type": {
                "coding": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/v2-0203",
                        "code": "MR",
                        "display": "Medical Record Number",
                    }
                ]
            },
            "value": "MRN-100001",
        }
    ],
    "active": True,
    "name": [
        {
            "use": "official",
            "family": "TestPatient",
            "given": ["Jane", "Marie"],
        }
    ],
    "telecom": [
        {"system": "phone", "value": "555-0101", "use": "home"},
    ],
    "gender": "female",
    "birthDate": "1978-06-15",
    "address": [
        {
            "use": "home",
            "line": ["123 Test Street"],
            "city": "Anytown",
            "state": "MA",
            "postalCode": "02101",
            "country": "US",
        }
    ],
    "communication": [
        {
            "language": {
                "coding": [
                    {
                        "system": "urn:ietf:bcp:47",
                        "code": "en",
                    }
                ]
            },
            "preferred": True,
        }
    ],
}

# ---------------------------------------------------------------------------
# Conditions: Type 2 Diabetes + Essential Hypertension
# ---------------------------------------------------------------------------
MOCK_CONDITIONS_BUNDLE: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 2,
    "entry": [
        {
            "resource": {
                "resourceType": "Condition",
                "id": "94f6a3e2-7b5c-4d19-ae08-1a2b3c4d5e6f",
                "meta": {"lastUpdated": "2024-06-01T09:15:00+00:00"},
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
                "category": [
                    {
                        "coding": [
                            {
                                "system": "http://terminology.hl7.org/CodeSystem/condition-category",
                                "code": "encounter-diagnosis",
                            }
                        ]
                    }
                ],
                "code": {
                    "coding": [
                        {
                            "system": "http://snomed.info/sct",
                            "code": "44054006",
                            "display": "Type 2 diabetes mellitus",
                        }
                    ],
                    "text": "Type 2 diabetes mellitus",
                },
                "subject": {"reference": "Patient/946da617-1234-5678-9abc-def012345678"},
                "onsetDateTime": "2020-03-10",
            }
        },
        {
            "resource": {
                "resourceType": "Condition",
                "id": "a8e1b4c7-3f92-4a6d-b510-2c3d4e5f6a7b",
                "meta": {"lastUpdated": "2024-06-01T09:15:00+00:00"},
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
                "category": [
                    {
                        "coding": [
                            {
                                "system": "http://terminology.hl7.org/CodeSystem/condition-category",
                                "code": "encounter-diagnosis",
                            }
                        ]
                    }
                ],
                "code": {
                    "coding": [
                        {
                            "system": "http://snomed.info/sct",
                            "code": "38341003",
                            "display": "Essential hypertension",
                        }
                    ],
                    "text": "Essential hypertension",
                },
                "subject": {"reference": "Patient/946da617-1234-5678-9abc-def012345678"},
                "onsetDateTime": "2019-08-22",
            }
        },
    ],
}

# ---------------------------------------------------------------------------
# Allergies: Penicillin — high criticality, anaphylaxis history
# ---------------------------------------------------------------------------
MOCK_ALLERGIES_BUNDLE: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 1,
    "entry": [
        {
            "resource": {
                "resourceType": "AllergyIntolerance",
                "id": "b7d2e9f1-4a83-4c56-9d12-3e4f5a6b7c8d",
                "meta": {"lastUpdated": "2023-09-12T11:30:00+00:00"},
                "clinicalStatus": {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/allergyintolerance-clinical",
                            "code": "active",
                            "display": "Active",
                        }
                    ]
                },
                "verificationStatus": {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/allergyintolerance-verification",
                            "code": "confirmed",
                            "display": "Confirmed",
                        }
                    ]
                },
                "type": "allergy",
                "category": ["medication"],
                "criticality": "high",
                "code": {
                    "coding": [
                        {
                            "system": "http://www.nlm.nih.gov/research/umls/rxnorm",
                            "code": "7980",
                            "display": "Penicillin",
                        }
                    ],
                    "text": "Penicillin",
                },
                "patient": {"reference": "Patient/946da617-1234-5678-9abc-def012345678"},
                "recordedDate": "2023-09-12",
                "reaction": [
                    {
                        "substance": {
                            "coding": [
                                {
                                    "system": "http://www.nlm.nih.gov/research/umls/rxnorm",
                                    "code": "7980",
                                    "display": "Penicillin",
                                }
                            ]
                        },
                        "manifestation": [
                            {
                                "coding": [
                                    {
                                        "system": "http://snomed.info/sct",
                                        "code": "39579001",
                                        "display": "Anaphylaxis",
                                    }
                                ]
                            }
                        ],
                        "severity": "severe",
                    }
                ],
            }
        },
    ],
}

# ---------------------------------------------------------------------------
# Medications: Metformin 500 mg BID + Lisinopril 10 mg QD
# ---------------------------------------------------------------------------
MOCK_MEDICATIONS_BUNDLE: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 2,
    "entry": [
        {
            "resource": {
                "resourceType": "MedicationRequest",
                "id": "c1a9d4e6-8b72-4f35-a9c1-5d6e7f8a9b0c",
                "meta": {"lastUpdated": "2024-01-15T16:45:00+00:00"},
                "status": "active",
                "intent": "order",
                "medicationCodeableConcept": {
                    "coding": [
                        {
                            "system": "http://www.nlm.nih.gov/research/umls/rxnorm",
                            "code": "860975",
                            "display": "Metformin hydrochloride 500 MG Oral Tablet",
                        }
                    ],
                    "text": "Metformin 500mg",
                },
                "subject": {"reference": "Patient/946da617-1234-5678-9abc-def012345678"},
                "authoredOn": "2024-01-15",
                "requester": {
                    "reference": "Practitioner/e3b0c442-98fc-1c14-b39f-7f8a9b0c1d2e",
                    "display": "Dr. Robert Smith",
                },
                "dosageInstruction": [
                    {
                        "text": "500mg twice daily with meals",
                        "timing": {
                            "code": {"text": "BID"},
                            "repeat": {"frequency": 2, "period": 1, "periodUnit": "d"},
                        },
                        "route": {
                            "coding": [
                                {
                                    "system": "http://snomed.info/sct",
                                    "code": "26643006",
                                    "display": "Oral",
                                }
                            ]
                        },
                    }
                ],
            }
        },
        {
            "resource": {
                "resourceType": "MedicationRequest",
                "id": "d2b8e5f7-9c83-4046-b0d2-6e7f8a9b0c1d",
                "meta": {"lastUpdated": "2023-11-20T10:20:00+00:00"},
                "status": "active",
                "intent": "order",
                "medicationCodeableConcept": {
                    "coding": [
                        {
                            "system": "http://www.nlm.nih.gov/research/umls/rxnorm",
                            "code": "314076",
                            "display": "Lisinopril 10 MG Oral Tablet",
                        }
                    ],
                    "text": "Lisinopril 10mg",
                },
                "subject": {"reference": "Patient/946da617-1234-5678-9abc-def012345678"},
                "authoredOn": "2023-11-20",
                "requester": {
                    "reference": "Practitioner/e3b0c442-98fc-1c14-b39f-7f8a9b0c1d2e",
                    "display": "Dr. Robert Smith",
                },
                "dosageInstruction": [
                    {
                        "text": "10mg once daily in the morning",
                        "timing": {
                            "code": {"text": "QD"},
                            "repeat": {"frequency": 1, "period": 1, "periodUnit": "d"},
                        },
                        "route": {
                            "coding": [
                                {
                                    "system": "http://snomed.info/sct",
                                    "code": "26643006",
                                    "display": "Oral",
                                }
                            ]
                        },
                    }
                ],
            }
        },
    ],
}

# ---------------------------------------------------------------------------
# Encounters: Office follow-up + ED visit for chest pain
# ---------------------------------------------------------------------------
MOCK_ENCOUNTERS_BUNDLE: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 2,
    "entry": [
        {
            "resource": {
                "resourceType": "Encounter",
                "id": "f4c7d8e9-0a1b-4c2d-e3f4-5a6b7c8d9e0f",
                "meta": {"lastUpdated": "2025-01-15T09:30:00+00:00"},
                "status": "finished",
                "class": {
                    "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
                    "code": "AMB",
                    "display": "ambulatory",
                },
                "type": [
                    {
                        "coding": [
                            {
                                "system": "http://snomed.info/sct",
                                "code": "185349003",
                                "display": "Office visit",
                            }
                        ],
                        "text": "Office visit",
                    }
                ],
                "subject": {"reference": "Patient/946da617-1234-5678-9abc-def012345678"},
                "participant": [
                    {
                        "individual": {
                            "reference": "Practitioner/e3b0c442-98fc-1c14-b39f-7f8a9b0c1d2e",
                            "display": "Dr. Robert Smith",
                        }
                    }
                ],
                "period": {
                    "start": "2025-01-15T09:00:00+00:00",
                    "end": "2025-01-15T09:30:00+00:00",
                },
                "reasonCode": [
                    {
                        "coding": [
                            {
                                "system": "http://snomed.info/sct",
                                "code": "185086009",
                                "display": "Follow-up visit",
                            }
                        ]
                    }
                ],
            }
        },
        {
            "resource": {
                "resourceType": "Encounter",
                "id": "a5d8e9f0-1b2c-4d3e-f4a5-6b7c8d9e0f1a",
                "meta": {"lastUpdated": "2024-11-04T02:45:00+00:00"},
                "status": "finished",
                "class": {
                    "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
                    "code": "EMER",
                    "display": "emergency",
                },
                "type": [
                    {
                        "coding": [
                            {
                                "system": "http://snomed.info/sct",
                                "code": "4525004",
                                "display": "Emergency department visit",
                            }
                        ],
                        "text": "Emergency department visit",
                    }
                ],
                "subject": {"reference": "Patient/946da617-1234-5678-9abc-def012345678"},
                "participant": [
                    {
                        "individual": {
                            "reference": "Practitioner/f4c1d553-a7e2-4b89-c1d3-8e9f0a1b2c3d",
                            "display": "Dr. Sarah Jones",
                        }
                    }
                ],
                "period": {
                    "start": "2024-11-03T22:15:00+00:00",
                    "end": "2024-11-04T02:45:00+00:00",
                },
                "reasonCode": [
                    {
                        "coding": [
                            {
                                "system": "http://snomed.info/sct",
                                "code": "29857009",
                                "display": "Chest pain",
                            }
                        ]
                    }
                ],
            }
        },
    ],
}

# ---------------------------------------------------------------------------
# Practitioners: Dr. Smith (Internal Med) + Dr. Jones (Cardiology)
# ---------------------------------------------------------------------------
MOCK_PRACTITIONERS_BUNDLE: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 2,
    "entry": [
        {
            "resource": {
                "resourceType": "Practitioner",
                "id": "e3b0c442-98fc-1c14-b39f-7f8a9b0c1d2e",
                "meta": {"lastUpdated": "2023-06-01T08:00:00+00:00"},
                "active": True,
                "name": [
                    {
                        "family": "Smith",
                        "given": ["Robert"],
                        "prefix": ["Dr."],
                    }
                ],
                "identifier": [
                    {
                        "system": "http://hl7.org/fhir/sid/us-npi",
                        "value": "1234567890",
                    }
                ],
                "qualification": [
                    {
                        "code": {
                            "coding": [
                                {
                                    "system": "http://snomed.info/sct",
                                    "code": "419192003",
                                    "display": "Internal Medicine",
                                }
                            ]
                        }
                    }
                ],
            }
        },
        {
            "resource": {
                "resourceType": "Practitioner",
                "id": "f4c1d553-a7e2-4b89-c1d3-8e9f0a1b2c3d",
                "meta": {"lastUpdated": "2023-06-01T08:00:00+00:00"},
                "active": True,
                "name": [
                    {
                        "family": "Jones",
                        "given": ["Sarah"],
                        "prefix": ["Dr."],
                    }
                ],
                "identifier": [
                    {
                        "system": "http://hl7.org/fhir/sid/us-npi",
                        "value": "0987654321",
                    }
                ],
                "qualification": [
                    {
                        "code": {
                            "coding": [
                                {
                                    "system": "http://snomed.info/sct",
                                    "code": "394579002",
                                    "display": "Cardiology",
                                }
                            ]
                        }
                    }
                ],
            }
        },
    ],
}

# ---------------------------------------------------------------------------
# Appointments: Follow-up + Lab work
# ---------------------------------------------------------------------------
MOCK_APPOINTMENTS_BUNDLE: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 2,
    "entry": [
        {
            "resource": {
                "resourceType": "Appointment",
                "id": "a1b2c3d4-e5f6-4a7b-8c9d-0e1f2a3b4c5d",
                "meta": {"lastUpdated": "2025-02-01T10:00:00+00:00"},
                "status": "booked",
                "appointmentType": {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/v2-0276",
                            "code": "FOLLOWUP",
                            "display": "Follow-up visit",
                        }
                    ]
                },
                "start": "2025-03-10T14:00:00+00:00",
                "end": "2025-03-10T14:30:00+00:00",
                "participant": [
                    {
                        "actor": {
                            "reference": "Patient/946da617-1234-5678-9abc-def012345678",
                            "display": "Jane TestPatient",
                        },
                        "status": "accepted",
                    },
                    {
                        "actor": {
                            "reference": "Practitioner/e3b0c442-98fc-1c14-b39f-7f8a9b0c1d2e",
                            "display": "Dr. Robert Smith",
                        },
                        "status": "accepted",
                    },
                ],
                "comment": "Follow-up for diabetes management. Bring glucose log.",
            }
        },
        {
            "resource": {
                "resourceType": "Appointment",
                "id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e",
                "meta": {"lastUpdated": "2025-02-01T10:00:00+00:00"},
                "status": "pending",
                "appointmentType": {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/v2-0276",
                            "code": "ROUTINE",
                            "display": "Lab work",
                        }
                    ]
                },
                "start": "2025-03-15T08:00:00+00:00",
                "end": "2025-03-15T08:15:00+00:00",
                "participant": [
                    {
                        "actor": {
                            "reference": "Patient/946da617-1234-5678-9abc-def012345678",
                            "display": "Jane TestPatient",
                        },
                        "status": "needs-action",
                    },
                ],
                "comment": "Fasting blood draw — HbA1c and lipid panel.",
            }
        },
    ],
}

# ---------------------------------------------------------------------------
# Vitals: BP 138/88 mmHg, HR 78/min, Temp 98.6°F, SpO2 98%
# ---------------------------------------------------------------------------
MOCK_VITALS_BUNDLE: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 5,
    "entry": [
        {
            "resource": {
                "resourceType": "Observation",
                "id": "e1f2a3b4-c5d6-4e7f-8a9b-0c1d2e3f4a5b",
                "meta": {"lastUpdated": "2025-02-20T10:30:00+00:00"},
                "status": "final",
                "category": [
                    {
                        "coding": [
                            {
                                "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                                "code": "vital-signs",
                                "display": "Vital Signs",
                            }
                        ]
                    }
                ],
                "code": {
                    "coding": [
                        {
                            "system": "http://loinc.org",
                            "code": "8480-6",
                            "display": "Systolic blood pressure",
                        }
                    ],
                    "text": "Systolic blood pressure",
                },
                "subject": {"reference": "Patient/946da617-1234-5678-9abc-def012345678"},
                "effectiveDateTime": "2025-02-20T10:30:00+00:00",
                "valueQuantity": {
                    "value": 138,
                    "unit": "mmHg",
                    "system": "http://unitsofmeasure.org",
                    "code": "mm[Hg]",
                },
            }
        },
        {
            "resource": {
                "resourceType": "Observation",
                "id": "f2a3b4c5-d6e7-4f8a-9b0c-1d2e3f4a5b6c",
                "meta": {"lastUpdated": "2025-02-20T10:30:00+00:00"},
                "status": "final",
                "category": [
                    {
                        "coding": [
                            {
                                "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                                "code": "vital-signs",
                                "display": "Vital Signs",
                            }
                        ]
                    }
                ],
                "code": {
                    "coding": [
                        {
                            "system": "http://loinc.org",
                            "code": "8462-4",
                            "display": "Diastolic blood pressure",
                        }
                    ],
                    "text": "Diastolic blood pressure",
                },
                "subject": {"reference": "Patient/946da617-1234-5678-9abc-def012345678"},
                "effectiveDateTime": "2025-02-20T10:30:00+00:00",
                "valueQuantity": {
                    "value": 88,
                    "unit": "mmHg",
                    "system": "http://unitsofmeasure.org",
                    "code": "mm[Hg]",
                },
            }
        },
        {
            "resource": {
                "resourceType": "Observation",
                "id": "a3b4c5d6-e7f8-4a9b-0c1d-2e3f4a5b6c7d",
                "meta": {"lastUpdated": "2025-02-20T10:30:00+00:00"},
                "status": "final",
                "category": [
                    {
                        "coding": [
                            {
                                "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                                "code": "vital-signs",
                                "display": "Vital Signs",
                            }
                        ]
                    }
                ],
                "code": {
                    "coding": [
                        {
                            "system": "http://loinc.org",
                            "code": "8867-4",
                            "display": "Heart rate",
                        }
                    ],
                    "text": "Heart rate",
                },
                "subject": {"reference": "Patient/946da617-1234-5678-9abc-def012345678"},
                "effectiveDateTime": "2025-02-20T10:30:00+00:00",
                "valueQuantity": {
                    "value": 78,
                    "unit": "/min",
                    "system": "http://unitsofmeasure.org",
                    "code": "/min",
                },
            }
        },
        {
            "resource": {
                "resourceType": "Observation",
                "id": "b4c5d6e7-f8a9-4b0c-1d2e-3f4a5b6c7d8e",
                "meta": {"lastUpdated": "2025-02-20T10:30:00+00:00"},
                "status": "final",
                "category": [
                    {
                        "coding": [
                            {
                                "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                                "code": "vital-signs",
                                "display": "Vital Signs",
                            }
                        ]
                    }
                ],
                "code": {
                    "coding": [
                        {
                            "system": "http://loinc.org",
                            "code": "8310-5",
                            "display": "Body temperature",
                        }
                    ],
                    "text": "Body temperature",
                },
                "subject": {"reference": "Patient/946da617-1234-5678-9abc-def012345678"},
                "effectiveDateTime": "2025-02-20T10:30:00+00:00",
                "valueQuantity": {
                    "value": 98.6,
                    "unit": "degF",
                    "system": "http://unitsofmeasure.org",
                    "code": "[degF]",
                },
            }
        },
        {
            "resource": {
                "resourceType": "Observation",
                "id": "c5d6e7f8-a9b0-4c1d-2e3f-4a5b6c7d8e9f",
                "meta": {"lastUpdated": "2025-02-20T10:30:00+00:00"},
                "status": "final",
                "category": [
                    {
                        "coding": [
                            {
                                "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                                "code": "vital-signs",
                                "display": "Vital Signs",
                            }
                        ]
                    }
                ],
                "code": {
                    "coding": [
                        {
                            "system": "http://loinc.org",
                            "code": "2708-6",
                            "display": "Oxygen saturation",
                        }
                    ],
                    "text": "Oxygen saturation",
                },
                "subject": {"reference": "Patient/946da617-1234-5678-9abc-def012345678"},
                "effectiveDateTime": "2025-02-20T10:30:00+00:00",
                "valueQuantity": {
                    "value": 98,
                    "unit": "%",
                    "system": "http://unitsofmeasure.org",
                    "code": "%",
                },
            }
        },
    ],
}
