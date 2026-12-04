import pytest

from cogobs.eval.alpha import report
from cogobs.eval.metrics import binary_summary, nominal_alpha


def test_binary_summary_reports_abstention_and_selective_accuracy():
    summary = binary_summary(
        [True, False, True, False],
        [True, True, None, False],
    )

    assert summary.total == 4
    assert summary.decided == 3
    assert summary.abstained == 1
    assert summary.false_positive == 1
    assert summary.coverage == 0.75
    assert summary.selective_accuracy == 2 / 3


def test_binary_summary_rejects_different_input_lengths():
    with pytest.raises(ValueError, match="same number"):
        binary_summary([True], [])


def test_nominal_alpha_computes_pairwise_agreement():
    assert nominal_alpha([[1, 1], [0, 0], [1, 0]]) == pytest.approx(4 / 9)


def test_nominal_alpha_is_undefined_without_expected_disagreement():
    assert nominal_alpha([[1, 1], [1, 1]]) is None


def test_alpha_report_includes_unit_count_and_bootstrap_interval():
    result = report([["a", "a"], ["b", "b"]], iterations=20, seed=1)

    assert result["alpha"] == 1
    assert result["n_units"] == 2
    assert result["ci_low"] == 1
    assert result["ci_high"] == 1


def test_alpha_report_handles_empty_units():
    result = report([], iterations=2)

    assert result == {
        "alpha": None,
        "ci_low": None,
        "ci_high": None,
        "valid": 0,
        "n_units": 0,
    }
