import pytest

from cogobs.l2.calibrate import MIN_FIT_N, CalibratorRegistry, Isotonic


def test_empty_registry_is_identity():
    assert CalibratorRegistry().apply("V5", "fa", 0.37) == 0.37


def test_registry_skips_cells_below_minimum_fit_size():
    registry = CalibratorRegistry()
    assert not registry.fit("V5", "fa", [0.9] * (MIN_FIT_N - 1), [1] * (MIN_FIT_N - 1))
    assert registry.skipped == {"V5|fa": MIN_FIT_N - 1}
    assert registry.fitted() == []
    assert registry.apply("V5", "fa", 0.9) == 0.9


def test_fitted_registry_changes_value():
    registry = CalibratorRegistry()
    xs = [0.1] * (MIN_FIT_N // 2) + [0.9] * (MIN_FIT_N // 2)
    ys = [0] * (MIN_FIT_N // 2) + [1] * (MIN_FIT_N // 2)

    assert registry.fit("V5", "fa", xs, ys)
    assert registry.apply("V5", "fa", 0.9) == 1.0
    assert registry.apply("V4", "fa", 0.37) == 0.37
    assert registry.fitted() == [("V5", "fa")]


def test_fit_pools_non_monotone_observations():
    registry = CalibratorRegistry()
    xs = [0.8, 0.2, 0.4, 0.2] * 5
    ys = [0, 1, 0, 0] * 5
    assert registry.fit("V5", "fa", xs, ys)

    calibrated = [registry.apply("V5", "fa", score) for score in (0.2, 0.4, 0.8)]
    assert calibrated == pytest.approx([0.25, 0.25, 0.25])


def test_fit_requires_aligned_samples():
    with pytest.raises(ValueError, match="equal lengths"):
        CalibratorRegistry().fit("V5", "fa", [0.1] * MIN_FIT_N, [1])


def test_save_and_load_round_trip(tmp_path):
    registry = CalibratorRegistry()
    xs = [0.1] * (MIN_FIT_N // 2) + [0.9] * (MIN_FIT_N // 2)
    ys = [0] * (MIN_FIT_N // 2) + [1] * (MIN_FIT_N // 2)
    registry.fit("V5", "fa", xs, ys)
    path = tmp_path / "calibration.json"

    registry.save(path)
    loaded = CalibratorRegistry.load(path)

    assert loaded.fitted() == [("V5", "fa")]
    assert loaded.apply("V5", "fa", 0.9) == 1.0


def test_isotonic_requires_minimum_points():
    with pytest.raises(ValueError, match=str(MIN_FIT_N)):
        Isotonic([0.5] * (MIN_FIT_N - 1), [0] * (MIN_FIT_N - 1))
