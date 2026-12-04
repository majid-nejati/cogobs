import pytest

from cogobs.l2.calibrate import CalibratorRegistry


def test_empty_registry_is_identity():
    assert CalibratorRegistry().apply("V5", "fa", 0.37) == 0.37


def test_fitted_registry_changes_value():
    registry = CalibratorRegistry()
    registry.fit("V5", "fa", [0.1, 0.5, 0.9], [0, 0, 1])

    assert registry.apply("V5", "fa", 0.9) == 1.0
    assert registry.apply("V4", "fa", 0.37) == 0.37


def test_fit_pools_non_monotone_observations():
    registry = CalibratorRegistry()
    registry.fit("V5", "fa", [0.8, 0.2, 0.4, 0.2], [0, 1, 0, 0])

    calibrated = [registry.apply("V5", "fa", score) for score in (0.2, 0.4, 0.8)]
    assert calibrated == pytest.approx([0.25, 0.25, 0.25])


def test_fit_requires_aligned_samples():
    with pytest.raises(ValueError, match="equal lengths"):
        CalibratorRegistry().fit("V5", "fa", [0.1, 0.9], [1])
