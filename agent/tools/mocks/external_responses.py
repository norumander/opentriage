"""Mock responses for external APIs (OpenFDA, RxNorm).

Use these for testing drug interaction checks without live API calls.
"""

from __future__ import annotations

from typing import Any

# RxNorm interaction API response for Metformin + Lisinopril (minor interaction)
MOCK_RXNORM_INTERACTION_MINOR: dict[str, Any] = {
    "fullInteractionTypeGroup": [
        {
            "sourceDisclaimer": "DrugBank",
            "sourceName": "DrugBank",
            "fullInteractionType": [
                {
                    "minConceptItem": {"rxcui": "860975", "name": "Metformin"},
                    "interactionPair": [
                        {
                            "interactionConcept": [
                                {"minConceptItem": {"rxcui": "860975", "name": "Metformin"}},
                                {"minConceptItem": {"rxcui": "314076", "name": "Lisinopril"}},
                            ],
                            "severity": "moderate",
                            "description": (
                                "Lisinopril may increase the hypoglycemic effect of "
                                "Metformin. Monitor blood glucose levels."
                            ),
                        }
                    ],
                }
            ],
        }
    ]
}

# RxNorm interaction API response for Warfarin + Aspirin (major interaction)
MOCK_RXNORM_INTERACTION_MAJOR: dict[str, Any] = {
    "fullInteractionTypeGroup": [
        {
            "sourceDisclaimer": "DrugBank",
            "sourceName": "DrugBank",
            "fullInteractionType": [
                {
                    "minConceptItem": {"rxcui": "11289", "name": "Warfarin"},
                    "interactionPair": [
                        {
                            "interactionConcept": [
                                {"minConceptItem": {"rxcui": "11289", "name": "Warfarin"}},
                                {"minConceptItem": {"rxcui": "1191", "name": "Aspirin"}},
                            ],
                            "severity": "high",
                            "description": (
                                "Aspirin may increase the anticoagulant effect of "
                                "Warfarin, significantly increasing the risk of "
                                "hemorrhage. This combination should be avoided or "
                                "closely monitored."
                            ),
                        }
                    ],
                }
            ],
        }
    ]
}

# RxNorm response for no interactions
MOCK_RXNORM_NO_INTERACTION: dict[str, Any] = {
    "fullInteractionTypeGroup": []
}

# OpenFDA drug adverse event response (simplified)
MOCK_OPENFDA_ADVERSE_EVENT: dict[str, Any] = {
    "meta": {
        "results": {"total": 150, "skip": 0, "limit": 1}
    },
    "results": [
        {
            "safetyreportid": "12345678",
            "serious": 1,
            "patient": {
                "drug": [
                    {
                        "medicinalproduct": "WARFARIN",
                        "openfda": {"rxcui": ["11289"]},
                        "drugindication": "ATRIAL FIBRILLATION",
                    }
                ],
                "reaction": [
                    {"reactionmeddrapt": "HAEMORRHAGE"},
                    {"reactionmeddrapt": "ANAEMIA"},
                ],
            },
        }
    ],
}
