import pytest

from cogobs.coding import active, consensus, per_coder


def _sheet(values):
    return {
        f"item-{index}": set(vectors)
        for index, vectors in enumerate(values)
    }


def test_consensus_is_per_item_and_ties_are_deterministic():
    sheets = {
        "coder-z": {"item-1": {"V1.2"}, "item-2": {"V1.1"}},
        "coder-a": {"item-1": {"V1.1"}},
    }

    assert consensus(sheets) == {"item-1": {"V1.1"}, "item-2": {"V1.1"}}
    assert consensus(dict(reversed(list(sheets.items())))) == consensus(sheets)


def test_per_coder_applies_sample_and_agreement_cutoffs():
    target = {}
    reference = {}
    for index in range(10):
        item = f"item-{index}"
        reference[item] = {"V1.1"}
        target[item] = {"V1.1"} if index < 4 else {"V1.2"}
    short = {f"short-{index}": {"V1.1"} for index in range(9)}
    sheets = {
        "target": target,
        "reference": reference,
        "short": short,
    }

    stats = per_coder(sheets)

    assert stats["target"] == {
        "n_items": 10,
        "agreement": 0.4,
        "excluded": True,
        "reason": "انحراف",
    }
    assert stats["reference"]["excluded"] is False
    assert stats["short"]["reason"] == "کم‌نمونه"
    assert active(sheets, stats) == {"reference": reference}


def test_jaccard_treats_two_empty_label_sets_as_full_agreement():
    stats = per_coder(
        {
            "empty-a": {f"item-{index}": set() for index in range(10)},
            "empty-b": {f"item-{index}": set() for index in range(10)},
        }
    )

    assert stats["empty-a"]["agreement"] == 1.0
    assert stats["empty-a"]["excluded"] is False


def test_invalid_sheet_labels_are_reported():
    with pytest.raises(TypeError, match="vectors must be a set"):
        consensus({"coder": {"item": ["V1.1"]}})


def test_outlier_coder_is_excluded():
    sheets = {
        "coder-a": _sheet([["V5.1"]] * 12),
        "coder-b": _sheet([["V5.1"]] * 12),
        "coder-c": _sheet([["V9.9"]] * 12),
    }

    assert per_coder(sheets)["coder-c"]["excluded"] is True


def test_coder_below_minimum_items_is_excluded():
    sheets = {
        "coder-a": _sheet([["V5.1"]] * 12),
        "coder-b": _sheet([["V5.1"]] * 12),
        "coder-c": {"item-0": {"V5.1"}},
    }

    assert per_coder(sheets)["coder-c"]["excluded"] is True


def test_active_coders_excludes_outlier_and_short_coder():
    sheets = {
        "coder-a": _sheet([["V5.1"]] * 12),
        "coder-b": _sheet([["V5.1"]] * 12),
        "coder-c": {"item-0": {"V5.1"}},
    }

    assert set(active(sheets, per_coder(sheets))) == {"coder-a", "coder-b"}
