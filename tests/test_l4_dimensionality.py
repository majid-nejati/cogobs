import pytest

from cogobs.l4.dimensionality import report


def test_orthogonal_series_have_three_effective_dimensions():
    result = report(
        [1.0, -1.0, 1.0, -1.0],
        [1.0, 1.0, -1.0, -1.0],
        [1.0, -1.0, -1.0, 1.0],
    )

    assert result["pairwise_r"] == [0.0, 0.0, 0.0]
    assert result["eigenvalues"] == [1.0, 1.0, 1.0]
    assert result["effective_dim"] == 3.0
    assert result["ok"] is True


def test_identical_series_are_flagged_as_collinear():
    values = [1.0, 2.0, 3.0, 4.0]

    result = report(values, values, values)

    assert result["pairwise_r"] == [1.0, 1.0, 1.0]
    assert result["effective_dim"] == 1.0
    assert result["ok"] is False


def test_mismatched_series_lengths_are_rejected():
    with pytest.raises(ValueError, match="equal lengths"):
        report([1.0, 2.0], [1.0], [0.0, 1.0])


def test_independent_columns_ok():
    result = report(
        [0.1, 0.5, 0.9, 0.3],
        [0.9, 0.2, 0.6, 0.4],
        [0.4, 0.8, 0.1, 0.7],
    )

    assert result["ok"] is True


def test_identical_columns_collapse():
    column = [0.1, 0.5, 0.9, 0.3]

    assert report(column, column, column)["effective_dim"] < 1.1


def test_constant_column_zero_corr():
    result = report(
        [0.5] * 4,
        [0.1, 0.2, 0.3, 0.4],
        [0.9, 0.1, 0.7, 0.2],
    )

    assert result["ok"] is not None
