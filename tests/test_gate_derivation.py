import json

import pytest

from cogobs.l2.gates import Gate, GateBoard


def fam(**kw):
    base = {
        "family": "V5",
        "lang": "fa",
        "alpha": 0.9,
        "ci_low": 0.85,
        "ci_high": 0.95,
        "support": 40,
    }
    base.update(kw)
    return Gate(**base)


def vec(derived=None, **kw):
    base = {
        "family": "V5",
        "lang": "fa",
        "alpha": 0.9,
        "ci_low": 0.85,
        "ci_high": 0.95,
        "scope": "vector",
        "vector": "V5.1",
        "support": 40,
        "derived": derived,
    }
    base.update(kw)
    return Gate(**base)


def test_family_only_is_not_product_ready():
    assert GateBoard([fam()]).product_ready("V5.1", "fa") is False


def test_derived_vector_gate_is_product_ready():
    board = GateBoard([fam(), vec(derived="family")])
    assert board.product_ready("V5.1", "fa") is True


def test_derived_rejected_when_strict():
    board = GateBoard([fam(), vec(derived="family")])
    assert board.product_ready("V5.1", "fa", strict=True) is False


def test_exact_real_gate_passes_strict():
    board = GateBoard([vec(derived=None)])
    assert board.product_ready("V5.1", "fa", strict=True) is True


def test_closed_vector_not_ready():
    board = GateBoard([vec(derived="family", alpha=0.4, ci_low=0.3)])
    assert board.product_ready("V5.1", "fa") is False


def test_parse_accepts_derived(tmp_path):
    path = tmp_path / "g.json"
    path.write_text(
        json.dumps(
            {
                "V5.1|fa": {
                    "family": "V5",
                    "lang": "fa",
                    "alpha": 0.9,
                    "ci": [0.85, 0.95],
                    "support": 40,
                    "scope": "vector",
                    "vector": "V5.1",
                    "derived": "family",
                }
            }
        ),
        encoding="utf-8",
    )
    assert GateBoard.from_file(path).product_ready("V5.1", "fa") is True


def test_parse_rejects_unknown_derived(tmp_path):
    path = tmp_path / "g.json"
    path.write_text(
        json.dumps(
            {
                "V5|fa": {
                    "family": "V5",
                    "lang": "fa",
                    "alpha": 0.9,
                    "ci": [0.85, 0.95],
                    "support": 40,
                    "derived": "bogus",
                }
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="derivation"):
        GateBoard.from_file(path)
