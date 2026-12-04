import json

import pytest

from cogobs.calib.isotonic import IsotonicCalibrator


def test_isotonic_calibrator_interpolates_and_clamps_scores(tmp_path):
    artifact = tmp_path / "calibration.json"
    artifact.write_text(
        json.dumps(
            {
                "version": 1,
                "curves": {"V1|fa": [[0.2, 0.1], [0.6, 0.5], [0.9, 0.8]]},
            }
        ),
        encoding="utf-8",
    )

    calibrator = IsotonicCalibrator.from_file(artifact)

    assert calibrator.apply("V1", "fa", 0.0) == 0.1
    assert calibrator.apply("V1", "fa", 0.4) == pytest.approx(0.3)
    assert calibrator.apply("V1", "fa", 1.0) == 0.8


def test_isotonic_calibrator_requires_a_curve_and_monotone_points():
    calibrator = IsotonicCalibrator({"V1|fa": [[0.0, 0.1], [1.0, 0.9]]})

    with pytest.raises(ValueError, match="No calibration curve"):
        calibrator.apply("V2", "fa", 0.5)

    with pytest.raises(ValueError, match="must be monotone"):
        IsotonicCalibrator({"V1|fa": [[0.0, 0.8], [1.0, 0.2]]})
