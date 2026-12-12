import json

import pytest

from cogobs.l2.gates import Gate, GateBoard


def fam(family, lang, alpha, ci_low=None, ci_high=None, support=30):
    return Gate(family, lang, alpha, ci_low, ci_high, "family", None, support)


def test_open_needs_support():
    assert fam("V5", "fa", 0.9, 0.85, 0.95, 5).state == "unverified"
    assert fam("V5", "fa", 0.9, 0.85, 0.95, 30).state == "open"


def test_open_needs_ci():
    assert fam("V5", "fa", 0.9, None, None).state == "edge"
    assert fam("V5", "fa", 0.9, 0.60, 0.95).state == "edge"


def test_closed_below_alpha():
    assert fam("V1", "fa", 0.5, 0.4, 0.6).state == "closed"


def test_vector_inherits_family():
    board = GateBoard([fam("V5", "fa", 0.9, 0.85, 0.95)])

    assert board.resolve("V5.1", "fa") == ("open", "inherited")
    assert board.allows("V5.1", "fa") is True
    assert board.product_ready("V5.1", "fa") is False


def test_exact_open_vector_is_product_ready():
    board = GateBoard(
        [
            fam("V5", "fa", 0.9, 0.85, 0.95),
            Gate("V5", "fa", 0.9, 0.85, 0.95, "vector", "V5.1", 40),
        ]
    )

    assert board.resolve("V5.1", "fa") == ("open", "exact")
    assert board.product_ready("V5.1", "fa") is True
    assert board.product_ready("V5.1", "fa", strict=True) is True


def test_derived_exact_gate_fails_strict_product_ready():
    board = GateBoard(
        [
            Gate(
                "V5",
                "fa",
                0.9,
                0.85,
                0.95,
                "vector",
                "V5.1",
                40,
                derived="family",
            )
        ]
    )

    assert board.product_ready("V5.1", "fa") is True
    assert board.product_ready("V5.1", "fa", strict=True) is False


def test_from_file_rejects_unknown_derivation(tmp_path):
    path = tmp_path / "g.json"
    path.write_text(
        json.dumps(
            {
                "V5.1|fa": {
                    "family": "V5",
                    "vector": "V5.1",
                    "scope": "vector",
                    "lang": "fa",
                    "alpha": 0.9,
                    "ci": [0.85, 0.95],
                    "support": 40,
                    "derived": "borrowed",
                }
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Unknown gate derivation"):
        GateBoard.from_file(path)


def test_vector_exact_wins():
    board = GateBoard(
        [
            fam("V5", "fa", 0.9, 0.85, 0.95),
            Gate("V5", "fa", 0.5, 0.4, 0.6, "vector", "V5.1", 40),
        ]
    )

    assert board.resolve("V5.1", "fa") == ("closed", "exact")


def test_missing_is_unverified():
    assert GateBoard([]).resolve("V9.1", "en") == ("unverified", "none")


def test_closed_blocks():
    board = GateBoard([fam("V1", "fa", 0.5, 0.4, 0.6)])

    assert board.allows("V1.1", "fa") is False


def test_from_file_loads_family_gate(tmp_path):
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
                }
            }
        ),
        encoding="utf-8",
    )

    assert GateBoard.from_file(str(path)).state("V5.1", "fa") == "open"


def test_from_file_uses_configured_support_minimum(tmp_path):
    path = tmp_path / "g.json"
    path.write_text(
        json.dumps(
            {
                "V5|fa": {
                    "family": "V5",
                    "lang": "fa",
                    "alpha": 0.9,
                    "ci": [0.85, 0.95],
                    "support": 20,
                }
            }
        ),
        encoding="utf-8",
    )

    board = GateBoard.from_file(path, min_support=25)

    assert board.state("V5.1", "fa") == "unverified"


def test_from_file_skips_null_alpha(tmp_path):
    path = tmp_path / "g.json"
    path.write_text(
        json.dumps(
            {
                "V1|fa": {
                    "family": "V1",
                    "lang": "fa",
                    "alpha": None,
                    "ci": None,
                    "support": 0,
                }
            }
        ),
        encoding="utf-8",
    )

    assert GateBoard.from_file(str(path)).resolve("V1.1", "fa") == (
        "unverified",
        "none",
    )


def test_closed_families():
    board = GateBoard(
        [
            fam("V1", "fa", 0.5, 0.4, 0.6),
            fam("V4", "ar", 0.9, 0.85, 0.95),
        ]
    )

    assert board.closed_families("fa") == {"V1"}
    assert board.closed_families("ar") == set()
