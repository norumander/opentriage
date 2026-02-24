"""Tests for PHI tokenization and re-hydration round-trip."""

from __future__ import annotations

import os

import pytest

from src.phi.patterns import find_all_phi
from src.phi.tokenizer import rehydrate_phi, tokenize_phi


class TestFindAllPhi:
    """Test PHI pattern detection."""

    def test_detects_ssn(self) -> None:
        matches = find_all_phi("SSN is 123-45-6789")
        assert "123-45-6789" in matches

    def test_detects_date_formats(self) -> None:
        matches = find_all_phi("DOB: 03/15/1985 and 1985-03-15")
        assert "03/15/1985" in matches
        assert "1985-03-15" in matches

    def test_detects_phone_number(self) -> None:
        matches = find_all_phi("Call (555) 123-4567 or 555-123-4567")
        assert any("555" in m and "4567" in m for m in matches)

    def test_detects_email(self) -> None:
        matches = find_all_phi("Email: patient@example.com")
        assert "patient@example.com" in matches

    def test_detects_name_with_context(self) -> None:
        matches = find_all_phi("Patient John Smith reports chest pain")
        assert "John Smith" in matches

    def test_detects_mrn(self) -> None:
        matches = find_all_phi("MRN: 12345678")
        assert "MRN: 12345678" in matches

    def test_no_false_positives_on_clinical_text(self) -> None:
        """Clinical terms should not trigger PHI detection."""
        matches = find_all_phi("hypertension with type 2 diabetes mellitus")
        assert len(matches) == 0

    def test_deduplicates_matches(self) -> None:
        matches = find_all_phi("DOB: 1985-03-15, born 1985-03-15")
        date_matches = [m for m in matches if m == "1985-03-15"]
        assert len(date_matches) == 1


class TestPhiTokenizationSecret:
    """Test PHI_TOKENIZATION_SECRET enforcement."""

    def test_missing_secret_raises_error(self) -> None:
        """Must raise RuntimeError if PHI_TOKENIZATION_SECRET is unset."""
        old_val = os.environ.pop("PHI_TOKENIZATION_SECRET", None)
        try:
            with pytest.raises(RuntimeError, match="PHI_TOKENIZATION_SECRET"):
                tokenize_phi("Patient John Smith")
        finally:
            if old_val is not None:
                os.environ["PHI_TOKENIZATION_SECRET"] = old_val

    def test_empty_secret_raises_error(self) -> None:
        os.environ["PHI_TOKENIZATION_SECRET"] = ""
        try:
            with pytest.raises(RuntimeError, match="PHI_TOKENIZATION_SECRET"):
                tokenize_phi("Patient John Smith")
        finally:
            os.environ["PHI_TOKENIZATION_SECRET"] = "test-secret-for-unit-tests"


class TestTokenizePhi:
    """Test HMAC-based PHI tokenization."""

    def setup_method(self) -> None:
        """Set a consistent test secret."""
        os.environ["PHI_TOKENIZATION_SECRET"] = "test-secret-for-unit-tests"

    def test_tokenizes_phi_values(self) -> None:
        text = "Patient John Smith has SSN 123-45-6789"
        deidentified, phi_map = tokenize_phi(text)

        assert "John Smith" not in deidentified
        assert "123-45-6789" not in deidentified
        assert "[PHI:" in deidentified
        assert len(phi_map) >= 2

    def test_tokens_are_deterministic(self) -> None:
        """Same input + same secret = same tokens."""
        _, map1 = tokenize_phi("Patient John Smith")
        _, map2 = tokenize_phi("Patient John Smith")
        assert map1 == map2

    def test_text_without_phi_unchanged(self) -> None:
        text = "chest pain with shortness of breath"
        deidentified, phi_map = tokenize_phi(text)
        assert deidentified == text
        assert len(phi_map) == 0

    def test_round_trip_preserves_original(self) -> None:
        """Tokenize then rehydrate should return the original text."""
        original = "Patient John Smith, DOB 1985-03-15, reports chest pain"
        deidentified, phi_map = tokenize_phi(original)
        restored = rehydrate_phi(deidentified, phi_map)
        assert restored == original

    def test_round_trip_with_multiple_phi_types(self) -> None:
        original = "Patient Jane Doe, SSN 987-65-4321, email jane@test.com"
        deidentified, phi_map = tokenize_phi(original)
        assert "Jane Doe" not in deidentified
        assert "987-65-4321" not in deidentified
        assert "jane@test.com" not in deidentified

        restored = rehydrate_phi(deidentified, phi_map)
        assert restored == original


class TestRehydratePhi:
    """Test PHI re-hydration from tokens."""

    def test_rehydrate_replaces_tokens(self) -> None:
        text = "Hello [PHI:abc12345], your appointment is on [PHI:def67890]"
        phi_map = {
            "[PHI:abc12345]": "John Smith",
            "[PHI:def67890]": "2025-03-15",
        }
        result = rehydrate_phi(text, phi_map)
        assert result == "Hello John Smith, your appointment is on 2025-03-15"

    def test_rehydrate_with_empty_map(self) -> None:
        text = "No PHI tokens here"
        result = rehydrate_phi(text, {})
        assert result == text

    def test_rehydrate_preserves_unmatched_tokens(self) -> None:
        text = "Hello [PHI:abc12345] and [PHI:unknown]"
        phi_map = {"[PHI:abc12345]": "John Smith"}
        result = rehydrate_phi(text, phi_map)
        assert "John Smith" in result
        assert "[PHI:unknown]" in result
