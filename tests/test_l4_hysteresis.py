from cogobs.l4.hysteresis import estimate


def test_insufficient_pairs_return_no_estimate():
    assert estimate([2.0] * 4, [1.0] * 4) == {
        "eta": None,
        "ci_low": None,
        "ci_high": None,
        "hysteretic": None,
        "n": 4,
    }


def test_bootstrap_is_reproducible_and_detects_hysteresis():
    construct = [2.0] * 5
    dismantle = [1.0] * 5

    result = estimate(construct, dismantle)

    assert result == {
        "eta": 2.0,
        "ci_low": 2.0,
        "ci_high": 2.0,
        "hysteretic": True,
        "n": 5,
    }
    assert estimate(construct, dismantle) == result


def test_zero_dismantling_energy_returns_no_estimate():
    result = estimate([1.0] * 5, [0.0] * 5)

    assert result["eta"] is None
    assert result["ci_low"] is None
    assert result["ci_high"] is None
    assert result["hysteretic"] is None
    assert result["n"] == 5


def test_bootstrap_can_report_no_hysteresis():
    result = estimate([1.0] * 5, [2.0] * 5)

    assert result["eta"] == 0.5
    assert result["hysteretic"] is False


def test_needs_min_pairs():
    assert estimate([1, 2], [1, 2])["eta"] is None


def test_hysteretic_when_construct_costs_more():
    result = estimate([3.0] * 10, [1.0] * 10)

    assert result["hysteretic"] is True
    assert result["eta"] > 1


def test_not_hysteretic_when_cheap():
    result = estimate([1.0] * 10, [3.0] * 10)

    assert result["hysteretic"] is False
