"""Curated maximum daily dose reference data for dosage range checking.

Sources:
- FDA-approved drug labels (via DailyMed)
- WHO ATC/DDD Index 2024 (Defined Daily Dose for reference)
- Clinical pharmacology references (Lexicomp, UpToDate)

Each entry maps a lowercase ingredient name to dosage bounds:
  - max_daily_mg: absolute maximum daily dose for adults (mg/day)
  - ddd_mg: WHO Defined Daily Dose in mg (statistical reference, NOT a max)
  - route: primary administration route ("O" oral, "P" parenteral, "R" rectal)
  - atc_code: WHO ATC level-5 code
  - notes: clinical context (e.g., reduced max in hepatic impairment)

IMPORTANT: This table is a safety net, not a substitute for clinical judgment.
Absence from this table does NOT mean a dose is safe — it means we lack data
to check it. Always flag unknown drugs to the clinician.
"""

from __future__ import annotations

from typing import TypedDict


class DoseEntry(TypedDict):
    max_daily_mg: float
    ddd_mg: float
    route: str
    atc_code: str
    notes: str


# Keyed by lowercase ingredient name (matches FHIR MedicationRequest display)
DOSE_TABLE: dict[str, DoseEntry] = {
    # --- Analgesics / Antipyretics ---
    "acetaminophen": {
        "max_daily_mg": 4000.0,
        "ddd_mg": 3000.0,
        "route": "O",
        "atc_code": "N02BE01",
        "notes": "Max 3000 mg/day in hepatic impairment or chronic alcohol use",
    },
    "paracetamol": {
        "max_daily_mg": 4000.0,
        "ddd_mg": 3000.0,
        "route": "O",
        "atc_code": "N02BE01",
        "notes": "Synonym for acetaminophen",
    },
    # --- NSAIDs ---
    "ibuprofen": {
        "max_daily_mg": 3200.0,
        "ddd_mg": 1200.0,
        "route": "O",
        "atc_code": "M01AE01",
        "notes": "OTC max 1200 mg/day; prescription max 3200 mg/day",
    },
    "naproxen": {
        "max_daily_mg": 1500.0,
        "ddd_mg": 500.0,
        "route": "O",
        "atc_code": "M01AE02",
        "notes": "Initial dose may be 750 mg, then 250 mg q8h",
    },
    "aspirin": {
        "max_daily_mg": 4000.0,
        "ddd_mg": 3000.0,
        "route": "O",
        "atc_code": "N02BA01",
        "notes": "Analgesic dose; cardioprotective dose is 75-325 mg/day",
    },
    "diclofenac": {
        "max_daily_mg": 150.0,
        "ddd_mg": 100.0,
        "route": "O",
        "atc_code": "M01AB05",
        "notes": "",
    },
    "celecoxib": {
        "max_daily_mg": 400.0,
        "ddd_mg": 200.0,
        "route": "O",
        "atc_code": "M01AH01",
        "notes": "Max 200 mg BID",
    },
    "meloxicam": {
        "max_daily_mg": 15.0,
        "ddd_mg": 15.0,
        "route": "O",
        "atc_code": "M01AC06",
        "notes": "",
    },
    # --- Opioids ---
    "tramadol": {
        "max_daily_mg": 400.0,
        "ddd_mg": 300.0,
        "route": "O",
        "atc_code": "N02AX02",
        "notes": "Max 300 mg/day in patients >75 years",
    },
    "codeine": {
        "max_daily_mg": 360.0,
        "ddd_mg": 100.0,
        "route": "O",
        "atc_code": "N02AA59",
        "notes": "Analgesic use; antitussive dose much lower",
    },
    "morphine": {
        "max_daily_mg": 200.0,
        "ddd_mg": 100.0,
        "route": "O",
        "atc_code": "N02AA01",
        "notes": "No true ceiling but >200 mg/day MEQ warrants specialist review",
    },
    "oxycodone": {
        "max_daily_mg": 160.0,
        "ddd_mg": 75.0,
        "route": "O",
        "atc_code": "N02AA05",
        "notes": "Opioid-naive patients start much lower",
    },
    "hydrocodone": {
        "max_daily_mg": 90.0,
        "ddd_mg": 30.0,
        "route": "O",
        "atc_code": "N02AA08",
        "notes": "Combined products limited by acetaminophen component",
    },
    # --- Cardiovascular ---
    "lisinopril": {
        "max_daily_mg": 80.0,
        "ddd_mg": 10.0,
        "route": "O",
        "atc_code": "C09AA03",
        "notes": "Heart failure max 40 mg; hypertension max 80 mg",
    },
    "enalapril": {
        "max_daily_mg": 40.0,
        "ddd_mg": 10.0,
        "route": "O",
        "atc_code": "C09AA02",
        "notes": "",
    },
    "losartan": {
        "max_daily_mg": 100.0,
        "ddd_mg": 50.0,
        "route": "O",
        "atc_code": "C09CA01",
        "notes": "",
    },
    "valsartan": {
        "max_daily_mg": 320.0,
        "ddd_mg": 80.0,
        "route": "O",
        "atc_code": "C09CA03",
        "notes": "",
    },
    "amlodipine": {
        "max_daily_mg": 10.0,
        "ddd_mg": 5.0,
        "route": "O",
        "atc_code": "C08CA01",
        "notes": "",
    },
    "metoprolol": {
        "max_daily_mg": 450.0,
        "ddd_mg": 150.0,
        "route": "O",
        "atc_code": "C07AB02",
        "notes": "Tartrate max 450 mg; succinate max 400 mg",
    },
    "atenolol": {
        "max_daily_mg": 100.0,
        "ddd_mg": 75.0,
        "route": "O",
        "atc_code": "C07AB03",
        "notes": "",
    },
    "carvedilol": {
        "max_daily_mg": 100.0,
        "ddd_mg": 37.5,
        "route": "O",
        "atc_code": "C07AG02",
        "notes": "Heart failure max 50 mg BID",
    },
    "hydrochlorothiazide": {
        "max_daily_mg": 50.0,
        "ddd_mg": 25.0,
        "route": "O",
        "atc_code": "C03AA03",
        "notes": "Doses >25 mg rarely add benefit, increase side effects",
    },
    "furosemide": {
        "max_daily_mg": 600.0,
        "ddd_mg": 40.0,
        "route": "O",
        "atc_code": "C03CA01",
        "notes": "Renal impairment may require high doses",
    },
    "spironolactone": {
        "max_daily_mg": 400.0,
        "ddd_mg": 75.0,
        "route": "O",
        "atc_code": "C03DA01",
        "notes": "Heart failure dose 25-50 mg; edema up to 400 mg",
    },
    # --- Statins ---
    "atorvastatin": {
        "max_daily_mg": 80.0,
        "ddd_mg": 20.0,
        "route": "O",
        "atc_code": "C10AA05",
        "notes": "",
    },
    "simvastatin": {
        "max_daily_mg": 40.0,
        "ddd_mg": 30.0,
        "route": "O",
        "atc_code": "C10AA01",
        "notes": "80 mg dose restricted due to myopathy risk",
    },
    "rosuvastatin": {
        "max_daily_mg": 40.0,
        "ddd_mg": 10.0,
        "route": "O",
        "atc_code": "C10AA07",
        "notes": "",
    },
    "pravastatin": {
        "max_daily_mg": 80.0,
        "ddd_mg": 20.0,
        "route": "O",
        "atc_code": "C10AA03",
        "notes": "",
    },
    # --- Anticoagulants ---
    "warfarin": {
        "max_daily_mg": 15.0,
        "ddd_mg": 7.5,
        "route": "O",
        "atc_code": "B01AA03",
        "notes": "Highly individualized; >15 mg/day is unusual",
    },
    "apixaban": {
        "max_daily_mg": 10.0,
        "ddd_mg": 10.0,
        "route": "O",
        "atc_code": "B01AF02",
        "notes": "5 mg BID standard; 2.5 mg BID if dose reduction criteria met",
    },
    "rivaroxaban": {
        "max_daily_mg": 20.0,
        "ddd_mg": 20.0,
        "route": "O",
        "atc_code": "B01AF01",
        "notes": "",
    },
    # --- Diabetes ---
    "metformin": {
        "max_daily_mg": 2550.0,
        "ddd_mg": 2000.0,
        "route": "O",
        "atc_code": "A10BA02",
        "notes": "Extended release max 2000 mg; immediate release max 2550 mg",
    },
    "glipizide": {
        "max_daily_mg": 40.0,
        "ddd_mg": 10.0,
        "route": "O",
        "atc_code": "A10BB07",
        "notes": "",
    },
    "glyburide": {
        "max_daily_mg": 20.0,
        "ddd_mg": 10.0,
        "route": "O",
        "atc_code": "A10BB01",
        "notes": "Micronized max 12 mg; non-micronized max 20 mg",
    },
    "sitagliptin": {
        "max_daily_mg": 100.0,
        "ddd_mg": 100.0,
        "route": "O",
        "atc_code": "A10BH01",
        "notes": "Reduce dose in renal impairment",
    },
    "empagliflozin": {
        "max_daily_mg": 25.0,
        "ddd_mg": 17.5,
        "route": "O",
        "atc_code": "A10BK03",
        "notes": "",
    },
    # --- Antibiotics ---
    "amoxicillin": {
        "max_daily_mg": 3000.0,
        "ddd_mg": 1500.0,
        "route": "O",
        "atc_code": "J01CA04",
        "notes": "High-dose for resistant strep: 90 mg/kg/day in children",
    },
    "azithromycin": {
        "max_daily_mg": 500.0,
        "ddd_mg": 300.0,
        "route": "O",
        "atc_code": "J01FA10",
        "notes": "Usually 500 mg day 1, then 250 mg days 2-5",
    },
    "ciprofloxacin": {
        "max_daily_mg": 1500.0,
        "ddd_mg": 1000.0,
        "route": "O",
        "atc_code": "J01MA02",
        "notes": "750 mg BID for severe infections",
    },
    "doxycycline": {
        "max_daily_mg": 300.0,
        "ddd_mg": 100.0,
        "route": "O",
        "atc_code": "J01AA02",
        "notes": "200 mg/day for most indications; 300 mg for severe acne",
    },
    "metronidazole": {
        "max_daily_mg": 4000.0,
        "ddd_mg": 1500.0,
        "route": "O",
        "atc_code": "J01XD01",
        "notes": "Varies widely by indication; C. diff max 1500 mg/day",
    },
    "trimethoprim": {
        "max_daily_mg": 640.0,
        "ddd_mg": 400.0,
        "route": "O",
        "atc_code": "J01EA01",
        "notes": "As TMP component of TMP-SMX",
    },
    # --- Psych / Neuro ---
    "sertraline": {
        "max_daily_mg": 200.0,
        "ddd_mg": 50.0,
        "route": "O",
        "atc_code": "N06AB06",
        "notes": "",
    },
    "fluoxetine": {
        "max_daily_mg": 80.0,
        "ddd_mg": 20.0,
        "route": "O",
        "atc_code": "N06AB03",
        "notes": "",
    },
    "escitalopram": {
        "max_daily_mg": 20.0,
        "ddd_mg": 10.0,
        "route": "O",
        "atc_code": "N06AB10",
        "notes": "Max 10 mg in elderly and hepatic impairment",
    },
    "citalopram": {
        "max_daily_mg": 40.0,
        "ddd_mg": 20.0,
        "route": "O",
        "atc_code": "N06AB04",
        "notes": "Max 20 mg in patients >60 or with hepatic impairment (QT risk)",
    },
    "duloxetine": {
        "max_daily_mg": 120.0,
        "ddd_mg": 60.0,
        "route": "O",
        "atc_code": "N06AX21",
        "notes": "",
    },
    "venlafaxine": {
        "max_daily_mg": 375.0,
        "ddd_mg": 100.0,
        "route": "O",
        "atc_code": "N06AX16",
        "notes": "",
    },
    "bupropion": {
        "max_daily_mg": 450.0,
        "ddd_mg": 300.0,
        "route": "O",
        "atc_code": "N06AX12",
        "notes": "Single dose max 150 mg (IR) or 450 mg (XL once daily)",
    },
    "trazodone": {
        "max_daily_mg": 600.0,
        "ddd_mg": 300.0,
        "route": "O",
        "atc_code": "N06AX05",
        "notes": "Hypnotic dose 50-100 mg; antidepressant up to 600 mg",
    },
    "gabapentin": {
        "max_daily_mg": 3600.0,
        "ddd_mg": 1800.0,
        "route": "O",
        "atc_code": "N03AX12",
        "notes": "",
    },
    "pregabalin": {
        "max_daily_mg": 600.0,
        "ddd_mg": 300.0,
        "route": "O",
        "atc_code": "N03AX16",
        "notes": "",
    },
    "lamotrigine": {
        "max_daily_mg": 500.0,
        "ddd_mg": 300.0,
        "route": "O",
        "atc_code": "N03AX09",
        "notes": "Titrate slowly; max varies by concomitant meds (valproate)",
    },
    "alprazolam": {
        "max_daily_mg": 10.0,
        "ddd_mg": 1.0,
        "route": "O",
        "atc_code": "N05BA12",
        "notes": "Panic disorder max 10 mg; anxiety max 4 mg",
    },
    "lorazepam": {
        "max_daily_mg": 10.0,
        "ddd_mg": 2.5,
        "route": "O",
        "atc_code": "N05BA06",
        "notes": "",
    },
    "zolpidem": {
        "max_daily_mg": 10.0,
        "ddd_mg": 10.0,
        "route": "O",
        "atc_code": "N05CF02",
        "notes": "Max 5 mg in women and elderly",
    },
    # --- Respiratory ---
    "montelukast": {
        "max_daily_mg": 10.0,
        "ddd_mg": 10.0,
        "route": "O",
        "atc_code": "R03DC03",
        "notes": "",
    },
    "prednisone": {
        "max_daily_mg": 80.0,
        "ddd_mg": 10.0,
        "route": "O",
        "atc_code": "H02AB07",
        "notes": "Short-term burst up to 60-80 mg; chronic use much lower",
    },
    # --- GI ---
    "omeprazole": {
        "max_daily_mg": 40.0,
        "ddd_mg": 20.0,
        "route": "O",
        "atc_code": "A02BC01",
        "notes": "Zollinger-Ellison may require higher doses",
    },
    "pantoprazole": {
        "max_daily_mg": 80.0,
        "ddd_mg": 40.0,
        "route": "O",
        "atc_code": "A02BC02",
        "notes": "",
    },
    "famotidine": {
        "max_daily_mg": 80.0,
        "ddd_mg": 40.0,
        "route": "O",
        "atc_code": "A02BA03",
        "notes": "",
    },
    # --- Thyroid ---
    "levothyroxine": {
        "max_daily_mg": 0.3,
        "ddd_mg": 0.15,
        "route": "O",
        "atc_code": "H03AA01",
        "notes": "300 mcg/day is unusual; typical 1.6 mcg/kg/day",
    },
}

# Aliases: map common name variants to canonical entries
DOSE_ALIASES: dict[str, str] = {
    "tylenol": "acetaminophen",
    "advil": "ibuprofen",
    "motrin": "ibuprofen",
    "aleve": "naproxen",
    "naprosyn": "naproxen",
    "voltaren": "diclofenac",
    "celebrex": "celecoxib",
    "mobic": "meloxicam",
    "ultram": "tramadol",
    "norco": "hydrocodone",
    "vicodin": "hydrocodone",
    "percocet": "oxycodone",
    "zestril": "lisinopril",
    "prinivil": "lisinopril",
    "vasotec": "enalapril",
    "cozaar": "losartan",
    "diovan": "valsartan",
    "norvasc": "amlodipine",
    "lopressor": "metoprolol",
    "toprol": "metoprolol",
    "tenormin": "atenolol",
    "coreg": "carvedilol",
    "lasix": "furosemide",
    "aldactone": "spironolactone",
    "lipitor": "atorvastatin",
    "zocor": "simvastatin",
    "crestor": "rosuvastatin",
    "coumadin": "warfarin",
    "eliquis": "apixaban",
    "xarelto": "rivaroxaban",
    "glucophage": "metformin",
    "januvia": "sitagliptin",
    "jardiance": "empagliflozin",
    "zoloft": "sertraline",
    "prozac": "fluoxetine",
    "lexapro": "escitalopram",
    "celexa": "citalopram",
    "cymbalta": "duloxetine",
    "effexor": "venlafaxine",
    "wellbutrin": "bupropion",
    "desyrel": "trazodone",
    "neurontin": "gabapentin",
    "lyrica": "pregabalin",
    "lamictal": "lamotrigine",
    "xanax": "alprazolam",
    "ativan": "lorazepam",
    "ambien": "zolpidem",
    "singulair": "montelukast",
    "prilosec": "omeprazole",
    "protonix": "pantoprazole",
    "pepcid": "famotidine",
    "synthroid": "levothyroxine",
    "augmentin": "amoxicillin",
    "zithromax": "azithromycin",
    "cipro": "ciprofloxacin",
    "flagyl": "metronidazole",
    "bactrim": "trimethoprim",
}


def lookup_max_daily_dose(drug_name: str) -> DoseEntry | None:
    """Look up dosage bounds for a drug by name (generic or brand).

    Returns None if the drug is not in the curated table.
    """
    name = drug_name.strip().lower()

    # Direct match
    if name in DOSE_TABLE:
        return DOSE_TABLE[name]

    # Alias match
    canonical = DOSE_ALIASES.get(name)
    if canonical and canonical in DOSE_TABLE:
        return DOSE_TABLE[canonical]

    # Substring match: check if any known ingredient is a word in the drug name
    # e.g., "acetaminophen 500 mg tablet" → matches "acetaminophen"
    for ingredient in DOSE_TABLE:
        if ingredient in name:
            return DOSE_TABLE[ingredient]

    return None
