import json

import pytest

from cogobs.l2.calibrate import CalibratorRegistry
from tools.fit_calibration import fit_calibration, read_pairs


def test_fit_calibration_reads_pairs_and_saves_registry(tmp_path):
    pair_path = tmp_path / "pairs.json"
    output = tmp_path / "nested" / "calibration.json"
    report_path = tmp_path / "reports" / "fit.json"
    pair_path.write_text(
        json.dumps(
            {
                "V5|fa": {
                    "fit": [[0.1, 0]] * 10 + [[0.9, 1]] * 10,
                    "holdout": [[0.1, 0], [0.9, 1]],
                },
                "V1|fa": {
                    "fit": [[0.4, 1], [0.6, 0]],
                    "holdout": [[0.4, 1], [0.6, 0]],
                },
            }
        ),
        encoding="utf-8",
    )

    fit_pairs, holdout_pairs = read_pairs(pair_path)
    report = fit_calibration(fit_pairs, holdout_pairs, output, report_path)
    registry = CalibratorRegistry.load(output)

    assert report["fitted_cells"] == {"V5|fa": 20}
    assert report["skipped_cells"] == {"V1|fa": 2}
    assert report["holdout_n"] == 4
    assert report["holdout_brier"] == pytest.approx(0.18)
    assert report["holdout_raw_brier"] == pytest.approx(0.185)
    assert json.loads(report_path.read_text(encoding="utf-8")) == report
    assert registry.apply("V5", "fa", 0.9) == 1.0
    assert registry.apply("V1", "fa", 0.7) == 0.7


def test_read_pairs_rejects_non_binary_labels(tmp_path):
    path = tmp_path / "pairs.json"
    path.write_text(
        json.dumps({"V5|fa": {"fit": [[0.4, 0.5]], "holdout": []}}),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="labels"):
        read_pairs(path)


def test_read_pairs_keeps_legacy_fit_only_mapping(tmp_path):
    path = tmp_path / "pairs.json"
    path.write_text(json.dumps({"V5|fa": [[0.4, 1]]}), encoding="utf-8")

    fit_pairs, holdout_pairs = read_pairs(path)

    assert fit_pairs == {("V5", "fa"): [(0.4, 1)]}
    assert holdout_pairs == {("V5", "fa"): []}
