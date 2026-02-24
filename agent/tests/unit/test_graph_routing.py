"""Tests for graph routing functions."""

from __future__ import annotations

from src.agent.graph import (
    _route_after_classify,
    _route_after_sanitize,
    _route_after_verify_inline,
    _route_after_verify_llm,
)


class TestRouteAfterSanitize:
    def test_injection_detected_routes_to_synthesize(self) -> None:
        assert _route_after_sanitize({"injection_detected": True}) == "synthesize"

    def test_no_injection_routes_to_classify(self) -> None:
        assert _route_after_sanitize({"injection_detected": False}) == "classify"

    def test_missing_key_routes_to_classify(self) -> None:
        assert _route_after_sanitize({}) == "classify"


class TestRouteAfterClassify:
    def test_out_of_scope_routes_to_synthesize(self) -> None:
        assert _route_after_classify({"classification": "OUT_OF_SCOPE"}) == "synthesize"

    def test_unsafe_routes_to_synthesize(self) -> None:
        assert _route_after_classify({"classification": "UNSAFE"}) == "synthesize"

    def test_symptom_routes_to_deidentify(self) -> None:
        assert _route_after_classify({"classification": "SYMPTOM"}) == "deidentify"

    def test_medication_routes_to_deidentify(self) -> None:
        assert _route_after_classify({"classification": "MEDICATION"}) == "deidentify"

    def test_general_routes_to_deidentify(self) -> None:
        assert _route_after_classify({"classification": "GENERAL"}) == "deidentify"

    def test_missing_classification_routes_to_deidentify(self) -> None:
        assert _route_after_classify({}) == "deidentify"


class TestRouteAfterVerifyInline:
    def test_hard_block_routes_to_synthesize(self) -> None:
        assert _route_after_verify_inline({"has_hard_block": True}) == "synthesize"

    def test_no_hard_block_routes_to_verify_llm(self) -> None:
        assert _route_after_verify_inline({"has_hard_block": False}) == "verify_llm"

    def test_missing_key_routes_to_verify_llm(self) -> None:
        assert _route_after_verify_inline({}) == "verify_llm"


class TestRouteAfterVerifyLlm:
    def test_low_confidence_routes_to_synthesize(self) -> None:
        assert _route_after_verify_llm({"confidence": 0.3}) == "synthesize"

    def test_threshold_confidence_routes_to_rehydrate(self) -> None:
        assert _route_after_verify_llm({"confidence": 0.6}) == "rehydrate"

    def test_high_confidence_routes_to_rehydrate(self) -> None:
        assert _route_after_verify_llm({"confidence": 0.9}) == "rehydrate"

    def test_zero_confidence_routes_to_synthesize(self) -> None:
        assert _route_after_verify_llm({"confidence": 0.0}) == "synthesize"

    def test_missing_key_routes_to_synthesize(self) -> None:
        """Default confidence 0.0 is below threshold."""
        assert _route_after_verify_llm({}) == "synthesize"
