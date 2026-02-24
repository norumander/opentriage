"""Realistic FHIR R4 JSON fixtures matching OpenEMR's output format.

Use these for testing without a live FHIR server. All patient data
is synthetic — no real PHI.
"""

from __future__ import annotations

from typing import Any

MOCK_PATIENT: dict[str, Any] = {
    "resourceType": "Patient",
    "id": "946da617-1234-5678-9abc-def012345678",
    "name": [
        {
            "use": "official",
            "family": "TestPatient",
            "given": ["Jane", "Marie"],
        }
    ],
    "birthDate": "1978-06-15",
    "gender": "female",
    "address": [
        {
            "use": "home",
            "line": ["123 Test Street"],
            "city": "Anytown",
            "state": "MA",
            "postalCode": "02101",
        }
    ],
}

MOCK_CONDITIONS_BUNDLE: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 2,
    "entry": [
        {
            "resource": {
                "resourceType": "Condition",
                "id": "cond-001",
                "clinicalStatus": {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
                            "code": "active",
                        }
                    ]
                },
                "code": {
                    "coding": [
                        {
                            "system": "http://snomed.info/sct",
                            "code": "44054006",
                            "display": "Type 2 diabetes mellitus",
                        }
                    ]
                },
                "subject": {"reference": "Patient/946da617-1234-5678-9abc-def012345678"},
                "onsetDateTime": "2020-03-10",
            }
        },
        {
            "resource": {
                "resourceType": "Condition",
                "id": "cond-002",
                "clinicalStatus": {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
                            "code": "active",
                        }
                    ]
                },
                "code": {
                    "coding": [
                        {
                            "system": "http://snomed.info/sct",
                            "code": "38341003",
                            "display": "Essential hypertension",
                        }
                    ]
                },
                "subject": {"reference": "Patient/946da617-1234-5678-9abc-def012345678"},
                "onsetDateTime": "2019-08-22",
            }
        },
    ],
}

MOCK_ALLERGIES_BUNDLE: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 1,
    "entry": [
        {
            "resource": {
                "resourceType": "AllergyIntolerance",
                "id": "allergy-001",
                "clinicalStatus": {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/allergyintolerance-clinical",
                            "code": "active",
                        }
                    ]
                },
                "code": {
                    "coding": [
                        {
                            "system": "http://www.nlm.nih.gov/research/umls/rxnorm",
                            "code": "7980",
                            "display": "Penicillin",
                        }
                    ]
                },
                "criticality": "high",
                "reaction": [
                    {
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
                "patient": {"reference": "Patient/946da617-1234-5678-9abc-def012345678"},
            }
        },
    ],
}

MOCK_MEDICATIONS_BUNDLE: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 2,
    "entry": [
        {
            "resource": {
                "resourceType": "MedicationRequest",
                "id": "med-001",
                "status": "active",
                "intent": "order",
                "medicationCodeableConcept": {
                    "coding": [
                        {
                            "system": "http://www.nlm.nih.gov/research/umls/rxnorm",
                            "code": "860975",
                            "display": "Metformin 500mg",
                        }
                    ]
                },
                "subject": {"reference": "Patient/946da617-1234-5678-9abc-def012345678"},
                "dosageInstruction": [
                    {
                        "text": "500mg twice daily",
                        "timing": {"code": {"text": "BID"}},
                        "route": {"coding": [{"display": "Oral"}]},
                    }
                ],
                "requester": {"display": "Dr. Smith"},
                "authoredOn": "2024-01-15",
            }
        },
        {
            "resource": {
                "resourceType": "MedicationRequest",
                "id": "med-002",
                "status": "active",
                "intent": "order",
                "medicationCodeableConcept": {
                    "coding": [
                        {
                            "system": "http://www.nlm.nih.gov/research/umls/rxnorm",
                            "code": "314076",
                            "display": "Lisinopril 10mg",
                        }
                    ]
                },
                "subject": {"reference": "Patient/946da617-1234-5678-9abc-def012345678"},
                "dosageInstruction": [
                    {
                        "text": "10mg once daily",
                        "timing": {"code": {"text": "QD"}},
                        "route": {"coding": [{"display": "Oral"}]},
                    }
                ],
                "requester": {"display": "Dr. Smith"},
                "authoredOn": "2023-11-20",
            }
        },
    ],
}

MOCK_ENCOUNTERS_BUNDLE: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 2,
    "entry": [
        {
            "resource": {
                "resourceType": "Encounter",
                "id": "enc-001",
                "status": "finished",
                "type": [
                    {
                        "coding": [
                            {
                                "system": "http://snomed.info/sct",
                                "code": "185349003",
                                "display": "Office visit",
                            }
                        ]
                    }
                ],
                "subject": {"reference": "Patient/946da617-1234-5678-9abc-def012345678"},
                "participant": [
                    {
                        "individual": {
                            "reference": "Practitioner/pract-001",
                            "display": "Dr. Smith",
                        }
                    }
                ],
                "period": {"start": "2025-01-15T09:00:00Z", "end": "2025-01-15T09:30:00Z"},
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
                "id": "enc-002",
                "status": "finished",
                "type": [
                    {
                        "coding": [
                            {
                                "system": "http://snomed.info/sct",
                                "code": "4525004",
                                "display": "Emergency department visit",
                            }
                        ]
                    }
                ],
                "subject": {"reference": "Patient/946da617-1234-5678-9abc-def012345678"},
                "participant": [
                    {
                        "individual": {
                            "reference": "Practitioner/pract-002",
                            "display": "Dr. Jones",
                        }
                    }
                ],
                "period": {"start": "2024-11-03T22:15:00Z", "end": "2024-11-04T02:45:00Z"},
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

MOCK_PRACTITIONERS_BUNDLE: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 2,
    "entry": [
        {
            "resource": {
                "resourceType": "Practitioner",
                "id": "pract-001",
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
                "id": "pract-002",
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

MOCK_APPOINTMENTS_BUNDLE: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 2,
    "entry": [
        {
            "resource": {
                "resourceType": "Appointment",
                "id": "appt-001",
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
                "start": "2025-03-10T14:00:00Z",
                "end": "2025-03-10T14:30:00Z",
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
                            "reference": "Practitioner/pract-001",
                            "display": "Dr. Smith",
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
                "id": "appt-002",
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
                "start": "2025-03-15T08:00:00Z",
                "end": "2025-03-15T08:15:00Z",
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

MOCK_VITALS_BUNDLE: dict[str, Any] = {
    "resourceType": "Bundle",
    "type": "searchset",
    "total": 3,
    "entry": [
        {
            "resource": {
                "resourceType": "Observation",
                "id": "obs-bp-sys-001",
                "status": "final",
                "category": [{"coding": [{"code": "vital-signs"}]}],
                "code": {
                    "coding": [
                        {"system": "http://loinc.org", "code": "8480-6", "display": "Systolic BP"}
                    ]
                },
                "effectiveDateTime": "2025-02-20T10:30:00Z",
                "valueQuantity": {"value": 138, "unit": "mmHg"},
                "subject": {"reference": "Patient/946da617-1234-5678-9abc-def012345678"},
            }
        },
        {
            "resource": {
                "resourceType": "Observation",
                "id": "obs-bp-dia-001",
                "status": "final",
                "category": [{"coding": [{"code": "vital-signs"}]}],
                "code": {
                    "coding": [
                        {"system": "http://loinc.org", "code": "8462-4", "display": "Diastolic BP"}
                    ]
                },
                "effectiveDateTime": "2025-02-20T10:30:00Z",
                "valueQuantity": {"value": 88, "unit": "mmHg"},
                "subject": {"reference": "Patient/946da617-1234-5678-9abc-def012345678"},
            }
        },
        {
            "resource": {
                "resourceType": "Observation",
                "id": "obs-hr-001",
                "status": "final",
                "category": [{"coding": [{"code": "vital-signs"}]}],
                "code": {
                    "coding": [
                        {"system": "http://loinc.org", "code": "8867-4", "display": "Heart rate"}
                    ]
                },
                "effectiveDateTime": "2025-02-20T10:30:00Z",
                "valueQuantity": {"value": 78, "unit": "/min"},
                "subject": {"reference": "Patient/946da617-1234-5678-9abc-def012345678"},
            }
        },
    ],
}
