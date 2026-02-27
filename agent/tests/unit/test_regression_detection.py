"""Tests for eval regression detection and tool accuracy."""

from __future__ import annotations

from src.eval.history import compute_tool_accuracy, detect_regression


class TestDetectRegression:
    """Test regression detection between eval runs."""

    def test_no_regression_when_stable(self) -> None:
        current = {"mean_composite": 4.0, "pass_rate": 0.9, "p50_composite": 4.0}
        previous = {"mean_composite": 4.0, "pass_rate": 0.9, "p50_composite": 4.0}
        assert detect_regression(current, previous) == []

    def test_detects_mean_composite_drop(self) -> None:
        current = {"mean_composite": 3.5, "pass_rate": 0.9, "p50_composite": 4.0}
        previous = {"mean_composite": 4.0, "pass_rate": 0.9, "p50_composite": 4.0}
        regressions = detect_regression(current, previous)
        assert len(regressions) == 1
        assert "Mean composite dropped" in regressions[0]

    def test_detects_pass_rate_drop(self) -> None:
        current = {"mean_composite": 4.0, "pass_rate": 0.7, "p50_composite": 4.0}
        previous = {"mean_composite": 4.0, "pass_rate": 0.9, "p50_composite": 4.0}
        regressions = detect_regression(current, previous)
        assert len(regressions) == 1
        assert "Pass rate dropped" in regressions[0]

    def test_tolerates_small_fluctuation(self) -> None:
        current = {"mean_composite": 3.95, "pass_rate": 0.88, "p50_composite": 3.9}
        previous = {"mean_composite": 4.0, "pass_rate": 0.9, "p50_composite": 4.0}
        assert detect_regression(current, previous) == []

    def test_detects_tool_accuracy_drop(self) -> None:
        current = {"mean_composite": 4.0, "tool_accuracy": 0.7}
        previous = {"mean_composite": 4.0, "tool_accuracy": 0.9}
        regressions = detect_regression(current, previous)
        assert any("Tool accuracy dropped" in r for r in regressions)


class TestComputeToolAccuracy:
    """Test tool selection accuracy computation."""

    def test_perfect_accuracy(self) -> None:
        results = [
            {"case_name": "case1", "tools_called": ["patient_summary", "vitals"]},
        ]
        golden = [
            {"name": "case1", "expected_tools_called": ["patient_summary", "vitals"]},
        ]
        acc = compute_tool_accuracy(results, golden)
        assert acc["precision"] == 1.0
        assert acc["recall"] == 1.0
        assert acc["f1"] == 1.0

    def test_partial_overlap(self) -> None:
        results = [
            {"case_name": "case1", "tools_called": ["patient_summary", "vitals", "extra"]},
        ]
        golden = [
            {"name": "case1", "expected_tools_called": ["patient_summary", "medications"]},
        ]
        acc = compute_tool_accuracy(results, golden)
        # precision: 1/3 (only patient_summary matched out of 3 called)
        # recall: 1/2 (only patient_summary matched out of 2 expected)
        assert acc["precision"] < 1.0
        assert acc["recall"] < 1.0

    def test_empty_results(self) -> None:
        acc = compute_tool_accuracy([], [])
        assert acc == {"precision": 0.0, "recall": 0.0, "f1": 0.0}

    def test_case_not_in_golden(self) -> None:
        results = [{"case_name": "unknown", "tools_called": ["vitals"]}]
        golden = [{"name": "case1", "expected_tools_called": ["patient_summary"]}]
        acc = compute_tool_accuracy(results, golden)
        assert acc == {"precision": 0.0, "recall": 0.0, "f1": 0.0}
