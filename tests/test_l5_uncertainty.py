from cogobs.l5.process import weights
from cogobs.l5.uncertainty import MIN_N, entropy, passes, u_p_given_v


def test_entropy_is_zero_for_empty_or_single():
    assert entropy({}) == 0.0
    assert entropy({1: 5}) == 0.0


def test_u_requires_minimum_support():
    vectors = ["V5.1"] * (MIN_N - 1)
    result = u_p_given_v(vectors, weights)
    assert result["V5.1"]["u"] is None
    assert result["V5.1"]["n"] == MIN_N - 1


def test_u_is_higher_for_more_peaked_weights():
    vectors = ["V4.1"] * MIN_N + ["V5.1"] * MIN_N
    result = u_p_given_v(vectors, weights)
    assert result["V4.1"]["u"] is not None
    assert result["V5.1"]["u"] is not None
    assert result["V4.1"]["u"] > result["V5.1"]["u"]


def test_passes_threshold():
    assert passes(0.8, 0.5) is True
    assert passes(0.4, 0.5) is False
    assert passes(None, 0.5) is False
