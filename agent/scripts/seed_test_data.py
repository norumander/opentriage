"""Seed test data into OpenEMR via FHIR API.

Creates a test patient with conditions, allergies, medications, and vitals
matching the mock fixtures in tools/mocks/fhir_responses.py.

Usage:
    python -m scripts.seed_test_data [--base-url URL]

Prerequisites:
    - OpenEMR Docker instance running
    - bootstrap_fhir.py already run and client enabled
    - .env configured with FHIR_CLIENT_ID and FHIR_PRIVATE_KEY_PATH
"""

from __future__ import annotations

import asyncio
import logging
import sys
from typing import Any

from dotenv import load_dotenv

from tools.fhir.client import FhirClient

# Write scopes needed for seeding — the default SMART_SCOPES are read-only
SMART_SCOPES_WRITE = (
    "openid "
    "system/Patient.read system/Patient.write "
    "system/Condition.read system/Condition.write "
    "system/AllergyIntolerance.read system/AllergyIntolerance.write "
    "system/MedicationRequest.read system/MedicationRequest.write "
    "system/Observation.read system/Observation.write"
)

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

# Test patient data matching tools/mocks/fhir_responses.py
TEST_PATIENT: dict[str, Any] = {
    "resourceType": "Patient",
    "name": [{"use": "official", "family": "TestPatient", "given": ["Jane", "Marie"]}],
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

TEST_CONDITIONS: list[dict[str, Any]] = [
    {
        "resourceType": "Condition",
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
        "onsetDateTime": "2020-03-10",
    },
    {
        "resourceType": "Condition",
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
        "onsetDateTime": "2019-08-22",
    },
]

TEST_ALLERGY: dict[str, Any] = {
    "resourceType": "AllergyIntolerance",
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
}

TEST_MEDICATIONS: list[dict[str, Any]] = [
    {
        "resourceType": "MedicationRequest",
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
        "dosageInstruction": [
            {
                "text": "500mg twice daily",
                "timing": {"code": {"text": "BID"}},
                "route": {"coding": [{"display": "Oral"}]},
            }
        ],
        "authoredOn": "2024-01-15",
    },
    {
        "resourceType": "MedicationRequest",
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
        "dosageInstruction": [
            {
                "text": "10mg once daily",
                "timing": {"code": {"text": "QD"}},
                "route": {"coding": [{"display": "Oral"}]},
            }
        ],
        "authoredOn": "2023-11-20",
    },
]

TEST_OBSERVATIONS: list[dict[str, Any]] = [
    {
        "resourceType": "Observation",
        "status": "final",
        "category": [{"coding": [{"code": "vital-signs"}]}],
        "code": {
            "coding": [{"system": "http://loinc.org", "code": "8480-6", "display": "Systolic BP"}]
        },
        "effectiveDateTime": "2025-02-20T10:30:00Z",
        "valueQuantity": {"value": 138, "unit": "mmHg"},
    },
    {
        "resourceType": "Observation",
        "status": "final",
        "category": [{"coding": [{"code": "vital-signs"}]}],
        "code": {
            "coding": [{"system": "http://loinc.org", "code": "8462-4", "display": "Diastolic BP"}]
        },
        "effectiveDateTime": "2025-02-20T10:30:00Z",
        "valueQuantity": {"value": 88, "unit": "mmHg"},
    },
    {
        "resourceType": "Observation",
        "status": "final",
        "category": [{"coding": [{"code": "vital-signs"}]}],
        "code": {
            "coding": [{"system": "http://loinc.org", "code": "8867-4", "display": "Heart rate"}]
        },
        "effectiveDateTime": "2025-02-20T10:30:00Z",
        "valueQuantity": {"value": 78, "unit": "/min"},
    },
]


async def find_existing_patient(client: FhirClient) -> str | None:
    """Search for existing test patient by name.

    Returns:
        Patient UUID if found, None otherwise.
    """
    try:
        bundle = await client.get("Patient", params={"family": "TestPatient", "given": "Jane"})
        entries = bundle.get("entry", [])
        if entries:
            patient_id: str = entries[0]["resource"]["id"]
            return patient_id
    except Exception:
        logger.debug("No existing test patient found")
    return None


async def seed_data() -> None:
    """Create test data via FHIR API."""
    client = FhirClient(scopes=SMART_SCOPES_WRITE)

    # Check for existing patient (idempotent)
    existing_id = await find_existing_patient(client)
    if existing_id:
        logger.info("Test patient already exists: %s", existing_id)
        patient_id = existing_id
    else:
        logger.info("Creating test patient ...")
        result = await client.post("Patient", TEST_PATIENT)
        patient_id = result["id"]
        logger.info("Patient created: %s", patient_id)

    patient_ref = f"Patient/{patient_id}"

    # Create conditions
    for condition in TEST_CONDITIONS:
        condition["subject"] = {"reference": patient_ref}
        result = await client.post("Condition", condition)
        logger.info("Condition created: %s", result.get("id", "?"))

    # Create allergy
    allergy = {**TEST_ALLERGY, "patient": {"reference": patient_ref}}
    result = await client.post("AllergyIntolerance", allergy)
    logger.info("Allergy created: %s", result.get("id", "?"))

    # Create medications
    for med in TEST_MEDICATIONS:
        med["subject"] = {"reference": patient_ref}
        result = await client.post("MedicationRequest", med)
        logger.info("Medication created: %s", result.get("id", "?"))

    # Create observations
    for obs in TEST_OBSERVATIONS:
        obs["subject"] = {"reference": patient_ref}
        result = await client.post("Observation", obs)
        logger.info("Observation created: %s", result.get("id", "?"))

    print(f"\nSeed complete. Patient ID: {patient_id}")
    print(f"Use this in .env: TEST_PATIENT_ID={patient_id}")


def main() -> None:
    """Run seed script."""
    load_dotenv()
    try:
        asyncio.run(seed_data())
    except Exception:
        logger.exception("Seed failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
