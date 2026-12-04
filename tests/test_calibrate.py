import json

import pytest

from cogobs.l2.calibrate import MIN_FIT_N, CalibratorRegistry, Isotonic

XS = [index / 40 for index in range(1, 41)]
YS = [0] * 20 + [1] * 20


def test_rejects_small_fit():
    with pytest.raises(ValueError):
        Isotonic(XS[: MIN_FIT_N - 1], YS[: MIN_FIT_N - 1])


def test_missing_cell_is_identity():
    assert CalibratorRegistry().apply("V5", "fa", 0.42) == 0.42


def test_thin_cell_is_skipped():
    registry = CalibratorRegistry()
    assert registry.fit("V5", "fa", [0.1, 0.2], [0, 1]) is False
    assert registry.skipped["V5|fa"] == 2
    assert registry.apply("V5", "fa", 0.7) == 0.7


def test_clamps_outside_range():
    isotonic = Isotonic(XS, YS)
    assert isotonic.predict(-1.0) == isotonic.predict(0.0)
    assert isotonic.predict(2.0) == isotonic.predict(1.0)


def test_monotone_output():
    isotonic = Isotonic(XS, YS)
    predictions = [isotonic.predict(score) for score in XS]
    assert predictions == sorted(predictions)


def test_roundtrip(tmp_path):
    registry = CalibratorRegistry()
    registry.fit("V5", "fa", XS, YS)
    path = tmp_path / "c.json"
    registry.save(str(path))

    assert CalibratorRegistry.load(str(path)).apply("V5", "fa", 0.99) == 1.0


def test_load_rejects_descending(tmp_path):
    path = tmp_path / "c.json"
    path.write_text(
        json.dumps({"V5|fa": [[0.2, 0.9], [0.8, 0.1]]}),
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        CalibratorRegistry.load(str(path))


def test_load_rejects_out_of_range(tmp_path):
    path = tmp_path / "c.json"
    path.write_text(json.dumps({"V5|fa": [[0.2, 1.7]]}), encoding="utf-8")
    with pytest.raises(ValueError):
        CalibratorRegistry.load(str(path))


def test_load_accepts_v1_artifact(tmp_path):
    path = tmp_path / "c.json"
    path.write_text(
        json.dumps(
            {"version": 1, "curves": {"V5|fa": [[0.2, 0.3], [0.8, 0.9]]}}
        ),
        encoding="utf-8",
    )

    assert CalibratorRegistry.load(path).apply("V5", "fa", 0.8) == 0.9
