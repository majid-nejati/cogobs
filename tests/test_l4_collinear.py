import math

import pytest

from cogobs.l4.collinear import MAX_SHRINK, ONSET_R, factor, shrink


def test_factor_is_zero_at_or_below_onset():
    assert factor(ONSET_R) == 0.0
    assert factor(0.0) == 0.0
    assert factor(float("nan")) == 0.0


def test_factor_ramps_to_max_shrink():
    assert factor(1.0) == MAX_SHRINK
    mid = ONSET_R + 0.5 * (1.0 - ONSET_R)
    assert factor(mid) == pytest.approx(0.5 * MAX_SHRINK)


def test_shrink_is_identity_without_lambda():
    values = [0.1, 0.5, 0.9]

    assert shrink(values, 0.0) == [0.1, 0.5, 0.9]
    assert shrink([], 0.5) == []


def test_shrink_pulls_values_toward_mean():
    values = [0.0, 1.0]

    assert shrink(values, 0.5) == [0.25, 0.75]
    assert shrink(values, 1.0) == [0.5, 0.5]
    assert math.isclose(sum(shrink(values, 0.3)), sum(values))
