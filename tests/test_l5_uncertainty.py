import math

from cogobs.l5.process import weights
from cogobs.l5.uncertainty import entropy, passes, u_p_given_v


def test_entropy_uniform():
    assert abs(entropy({1: 1, 2: 1}) - math.log(2)) < 1e-9


def test_entropy_single():
    assert entropy({1: 5}) == 0.0


def test_entropy_empty():
    assert entropy({}) == 0.0


def test_specific_vector_high_u():
    result = u_p_given_v(["V7.1"] * 20, weights)
    assert result["V7.1"]["u"] is not None and result["V7.1"]["u"] > 0.9


def test_spread_vector_lower_u():
    a = u_p_given_v(["V6.1"] * 20, weights)["V6.1"]["u"]
    b = u_p_given_v(["V7.1"] * 20, weights)["V7.1"]["u"]
    assert a < b


def test_min_n_guard():
    assert u_p_given_v(["V7.1"] * 3, weights)["V7.1"]["u"] is None


def test_passes():
    assert passes(0.8, 0.7) and not passes(None, 0.7)
