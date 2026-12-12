from cogobs.l4.collinear import factor, shrink


def test_no_shrink_below_onset():
    assert factor(0.2) == 0.0


def test_shrink_grows_with_correlation():
    assert factor(0.9) > factor(0.5) > 0


def test_shrink_capped():
    assert factor(1.0) == 0.6


def test_shrink_pulls_to_mean():
    out = shrink([0.0, 1.0], 0.5)
    assert out == [0.25, 0.75]


def test_shrink_empty():
    assert shrink([], 0.5) == []
