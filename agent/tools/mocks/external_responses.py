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
MOCK_RXNORM_NO_INTERACTION: dict[str, Any] = {"fullInteractionTypeGroup": []}

# OpenFDA drug adverse event response (simplified)
MOCK_OPENFDA_ADVERSE_EVENT: dict[str, Any] = {
    "meta": {"results": {"total": 150, "skip": 0, "limit": 1}},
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

# OpenFDA drug label response for Metformin (860975)
MOCK_OPENFDA_DRUG_LABEL_METFORMIN: dict[str, Any] = {
    "meta": {"results": {"total": 1, "skip": 0, "limit": 1}},
    "results": [
        {
            "openfda": {
                "brand_name": ["METFORMIN HYDROCHLORIDE"],
                "rxcui": ["860975"],
            },
            "drug_interactions": [
                "Cationic drugs (e.g., amiloride, digoxin, morphine, procainamide, "
                "quinidine, quinine, ranitidine, triamterene, trimethoprim, or "
                "vancomycin) that are eliminated by renal tubular secretion "
                "theoretically have the potential for interaction with metformin."
            ],
            "warnings": [
                "Lactic Acidosis: Metformin hydrochloride tablets are "
                "contraindicated in patients with renal impairment. Lactic acidosis "
                "is a serious metabolic complication that can occur due to metformin "
                "accumulation. The risk increases with conditions such as sepsis, "
                "dehydration, excess alcohol intake, hepatic impairment, and acute "
                "congestive heart failure."
            ],
        }
    ],
}

# OpenFDA drug label response for Warfarin (11289) — has serious keywords
MOCK_OPENFDA_DRUG_LABEL_WARFARIN: dict[str, Any] = {
    "meta": {"results": {"total": 1, "skip": 0, "limit": 1}},
    "results": [
        {
            "openfda": {
                "brand_name": ["WARFARIN SODIUM"],
                "rxcui": ["11289"],
            },
            "drug_interactions": [
                "Drugs that increase the risk of bleeding when used with warfarin "
                "include anticoagulants, antiplatelet agents, and NSAIDs. Aspirin is "
                "contraindicated with warfarin due to life-threatening hemorrhage risk."
            ],
            "warnings": [
                "WARNING: BLEEDING RISK. Warfarin sodium can cause fatal or serious "
                "hemorrhagic events. Do not use in patients with active pathological "
                "bleeding. This combination is contraindicated and can be "
                "life-threatening."
            ],
        }
    ],
}

# OpenFDA empty response (no results)
MOCK_OPENFDA_DRUG_LABEL_EMPTY: dict[str, Any] = {
    "meta": {"results": {"total": 0, "skip": 0, "limit": 1}},
    "results": [],
}
