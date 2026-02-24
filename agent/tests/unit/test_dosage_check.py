"""Tests for dosage range checking — max daily dose and DDD bounds."""

from __future__ import annotations

import pytest

from data.max_daily_doses import DOSE_ALIASES, DOSE_TABLE, lookup_max_daily_dose
from src.agent.state import VerificationSeverity
from src.verification.inline import (
    _parse_daily_dose_mg,
    check_dosage_bounds,
)

# ---------------------------------------------------------------------------
# lookup_max_daily_dose
# ---------------------------------------------------------------------------


class TestLookupMaxDailyDose:
    """Tests for the dose table lookup function."""

    def test_direct_generic_name(self) -> None:
        entry = lookup_max_daily_dose("acetaminophen")
        assert entry is not None
        assert entry["max_daily_mg"] == 4000.0

    def test_case_insensitive(self) -> None:
        entry = lookup_max_daily_dose("Acetaminophen")
        assert entry is not None
        assert entry["max_daily_mg"] == 4000.0

    def test_brand_name_alias(self) -> None:
        entry = lookup_max_daily_dose("tylenol")
        assert entry is not None
        assert entry["max_daily_mg"] == 4000.0

    def test_brand_name_case_insensitive(self) -> None:
        entry = lookup_max_daily_dose("Lipitor")
        assert entry is not None
        assert entry["atc_code"] == "C10AA05"

    def test_substring_in_full_name(self) -> None:
        """e.g., 'acetaminophen 500 mg tablet' should match 'acetaminophen'."""
        entry = lookup_max_daily_dose("acetaminophen 500 mg oral tablet")
        assert entry is not None
        assert entry["max_daily_mg"] == 4000.0

    def test_unknown_drug_returns_none(self) -> None:
        assert lookup_max_daily_dose("xyzzy_unknown_drug") is None

    def test_empty_string_returns_none(self) -> None:
        assert lookup_max_daily_dose("") is None

    def test_whitespace_stripped(self) -> None:
        entry = lookup_max_daily_dose("  ibuprofen  ")
        assert entry is not None
        assert entry["max_daily_mg"] == 3200.0

    def test_all_aliases_resolve(self) -> None:
        """Every alias in DOSE_ALIASES should resolve to a valid DOSE_TABLE entry."""
        for alias, canonical in DOSE_ALIASES.items():
            assert canonical in DOSE_TABLE, f"Alias '{alias}' → '{canonical}' not in DOSE_TABLE"


# ---------------------------------------------------------------------------
# _parse_daily_dose_mg
# ---------------------------------------------------------------------------


class TestParseDailyDoseMg:
    """Tests for daily dose extraction from medication data."""

    def test_simple_mg_once_daily(self) -> None:
        med = {"dosage": "500 mg", "frequency": "once daily"}
        assert _parse_daily_dose_mg(med) == 500.0

    def test_bid_frequency(self) -> None:
        med = {"dosage": "250 mg", "frequency": "BID"}
        assert _parse_daily_dose_mg(med) == 500.0

    def test_tid_frequency(self) -> None:
        med = {"dosage": "200 mg", "frequency": "three times daily"}
        assert _parse_daily_dose_mg(med) == 600.0

    def test_qid_frequency(self) -> None:
        med = {"dosage": "100 mg", "frequency": "QID"}
        assert _parse_daily_dose_mg(med) == 400.0

    def test_every_4_hours(self) -> None:
        med = {"dosage": "500 mg", "frequency": "every 4 hours"}
        assert _parse_daily_dose_mg(med) == 3000.0

    def test_every_12_hours(self) -> None:
        med = {"dosage": "500 mg", "frequency": "every 12 hours"}
        assert _parse_daily_dose_mg(med) == 1000.0

    def test_no_unit_returns_none(self) -> None:
        med = {"dosage": "2 tablets", "frequency": "daily"}
        assert _parse_daily_dose_mg(med) is None

    def test_empty_dosage_returns_none(self) -> None:
        med = {"dosage": "", "frequency": "daily"}
        assert _parse_daily_dose_mg(med) is None

    def test_missing_dosage_returns_none(self) -> None:
        med = {"frequency": "daily"}
        assert _parse_daily_dose_mg(med) is None

    def test_decimal_dose(self) -> None:
        med = {"dosage": "0.15 mg", "frequency": "once daily"}
        assert _parse_daily_dose_mg(med) == pytest.approx(0.15)

    def test_no_space_between_number_and_mg(self) -> None:
        med = {"dosage": "500mg", "frequency": "daily"}
        assert _parse_daily_dose_mg(med) == 500.0

    def test_empty_frequency_defaults_once_daily(self) -> None:
        med = {"dosage": "10 mg", "frequency": ""}
        assert _parse_daily_dose_mg(med) == 10.0

    def test_twice_daily_keyword(self) -> None:
        med = {"dosage": "5 mg", "frequency": "twice daily"}
        assert _parse_daily_dose_mg(med) == 10.0


# ---------------------------------------------------------------------------
# check_dosage_bounds
# ---------------------------------------------------------------------------


class TestCheckDosageBounds:
    """Tests for the full dosage bounds verification function."""

    def test_dose_within_bounds_no_findings(self) -> None:
        meds = [{"name": "acetaminophen", "dosage": "500 mg", "frequency": "every 6 hours"}]
        findings = check_dosage_bounds(meds)
        assert len(findings) == 0  # 2000 mg/day < 4000 max

    def test_dose_exceeds_max_hard_block(self) -> None:
        meds = [{"name": "acetaminophen", "dosage": "1000 mg", "frequency": "every 4 hours"}]
        findings = check_dosage_bounds(meds)
        assert len(findings) == 1
        assert findings[0].severity == VerificationSeverity.HARD_BLOCK
        assert findings[0].check_name == "dosage_exceeds_max"
        assert "6000" in findings[0].message  # 1000 * 6 = 6000 mg/day

    def test_dose_above_2x_ddd_soft_flag(self) -> None:
        """Dose above 2x DDD but within FDA max should be SOFT_FLAG."""
        # Ibuprofen DDD = 1200, max = 3200
        # 800 mg TID = 2400 > 2*1200 = 2400 ... exactly at boundary, no flag
        # 800 mg QID = 3200 > 2*1200 → SOFT_FLAG (still at max, so not HARD_BLOCK)
        meds = [{"name": "ibuprofen", "dosage": "900 mg", "frequency": "three times daily"}]
        findings = check_dosage_bounds(meds)
        # 2700 mg/day > 2*1200=2400 DDD, < 3200 max → soft flag
        assert len(findings) == 1
        assert findings[0].severity == VerificationSeverity.SOFT_FLAG
        assert findings[0].check_name == "dosage_above_ddd"

    def test_unknown_drug_no_findings(self) -> None:
        meds = [{"name": "unknownium", "dosage": "9999 mg", "frequency": "daily"}]
        findings = check_dosage_bounds(meds)
        assert len(findings) == 0

    def test_unparseable_dose_no_findings(self) -> None:
        meds = [{"name": "acetaminophen", "dosage": "2 tablets", "frequency": "daily"}]
        findings = check_dosage_bounds(meds)
        assert len(findings) == 0

    def test_brand_name_matched(self) -> None:
        """Brand names should be resolved via alias table."""
        meds = [{"name": "Lipitor", "dosage": "100 mg", "frequency": "once daily"}]
        findings = check_dosage_bounds(meds)
        # 100 mg > atorvastatin max 80 mg → HARD_BLOCK
        assert len(findings) == 1
        assert findings[0].severity == VerificationSeverity.HARD_BLOCK

    def test_multiple_meds_independent(self) -> None:
        meds = [
            {"name": "acetaminophen", "dosage": "500 mg", "frequency": "QID"},  # 2000, OK
            {"name": "ibuprofen", "dosage": "1200 mg", "frequency": "QID"},  # 4800 > 3200, BLOCK
        ]
        findings = check_dosage_bounds(meds)
        assert len(findings) == 1
        assert findings[0].check_name == "dosage_exceeds_max"
        assert "ibuprofen" in findings[0].message.lower()

    def test_details_contain_dose_info(self) -> None:
        meds = [{"name": "atorvastatin", "dosage": "100 mg", "frequency": "daily"}]
        findings = check_dosage_bounds(meds)
        assert len(findings) == 1
        details = findings[0].details
        assert details["prescribed_daily_mg"] == 100.0
        assert details["max_daily_mg"] == 80.0
        assert "assumption" in details

    def test_hard_block_message_includes_assumption(self) -> None:
        """Clinicians should see how the daily dose was derived and the data source caveat."""
        meds = [{"name": "acetaminophen", "dosage": "1000 mg", "frequency": "every 4 hours"}]
        findings = check_dosage_bounds(meds)
        msg = findings[0].message
        assert "curated reference table" in msg
        assert "Verify against current prescribing information" in msg
        assert "1000 mg" in msg  # shows the per-dose input
        assert "every 4 hours" in msg  # shows the frequency input
        assert "6000 mg/day" in msg  # shows the computed total

    def test_soft_flag_message_includes_assumption(self) -> None:
        meds = [{"name": "ibuprofen", "dosage": "900 mg", "frequency": "three times daily"}]
        findings = check_dosage_bounds(meds)
        msg = findings[0].message
        assert "curated reference table" in msg
        assert "Verify against current prescribing information" in msg

    def test_assumption_shows_assumed_frequency_when_missing(self) -> None:
        """When frequency is empty, assumption should say 'once daily (assumed)'."""
        meds = [{"name": "atorvastatin", "dosage": "100 mg", "frequency": ""}]
        findings = check_dosage_bounds(meds)
        assert "once daily (assumed)" in findings[0].details["assumption"]

    def test_levothyroxine_mcg_range(self) -> None:
        """Levothyroxine max is 0.3 mg (300 mcg). Test small-number handling."""
        meds = [{"name": "levothyroxine", "dosage": "0.15 mg", "frequency": "daily"}]
        findings = check_dosage_bounds(meds)
        assert len(findings) == 0  # 0.15 mg < 0.3 mg max

    def test_levothyroxine_exceeds_max(self) -> None:
        meds = [{"name": "levothyroxine", "dosage": "0.5 mg", "frequency": "daily"}]
        findings = check_dosage_bounds(meds)
        assert len(findings) == 1
        assert findings[0].severity == VerificationSeverity.HARD_BLOCK

    def test_empty_medication_list(self) -> None:
        assert check_dosage_bounds([]) == []

    def test_medication_missing_name(self) -> None:
        meds = [{"dosage": "500 mg", "frequency": "daily"}]
        findings = check_dosage_bounds(meds)
        assert len(findings) == 0
