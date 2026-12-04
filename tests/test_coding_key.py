import csv

import pytest

from cogobs.coding import Task, score, write_key


def test_write_key_uses_explicit_source_mapping_and_calibration_tasks_only(
    tmp_path,
):
    tasks = [
        Task("item-1", "fa", "V1", "متن", "calib"),
        Task("item-2", "en", "V1", "text", "main"),
        Task("item-3", "en", "V2", "text", "calib"),
    ]
    pack_map = {
        "item-1": {
            "doc_id": "doc-1",
            "family": "V1",
            "vectors": ["V1.1"],
        },
        "item-3": {
            "doc_id": "doc-3",
            "family": "V2",
            "vectors": ["V2.2"],
        },
    }
    destination = tmp_path / "nested" / "key.csv"

    assert write_key(tasks, pack_map, destination) == 2
    with destination.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    assert rows == [
        {"item_id": "item-1", "lang": "fa", "family": "V1", "vectors": "V1.1"},
        {"item_id": "item-3", "lang": "en", "family": "V2", "vectors": "V2.2"},
    ]

    with pytest.raises(FileExistsError):
        write_key(tasks, pack_map, destination)


def test_write_key_fails_when_a_calibration_item_has_no_gold_mapping(tmp_path):
    tasks = [Task("item-1", "fa", "V1", "متن", "calib")]

    with pytest.raises(ValueError, match="No pack mapping"):
        write_key(tasks, {}, tmp_path / "key.csv")


def test_write_key_requires_vectors_for_calibration_items(tmp_path):
    task = Task("item-1", "fa", "V1", "متن", "calib")
    pack_map = {
        "item-1": {"doc_id": "doc-1", "family": "V1", "vectors": []}
    }

    with pytest.raises(ValueError, match="no mapped vectors"):
        write_key([task], pack_map, tmp_path / "key.csv")


def test_score_treats_vector_sets_as_nominal_labels_and_applies_threshold():
    key = {
        "item-1": {"V1.1"},
        "item-2": {"V1.1"},
        "item-3": {"V1.2"},
        "item-4": {"V1.2"},
    }
    returns = {
        "accurate": {
            item: vectors.copy() for item, vectors in key.items()
        },
        "inconsistent": {
            "item-1": {"V1.1"},
            "item-2": {"V1.2"},
            "item-3": {"V1.2"},
            "item-4": {"V1.1"},
        },
    }

    results = score(returns, key)

    assert results["accurate"] == {"alpha": 1.0, "n": 4, "passed": True}
    assert results["inconsistent"]["passed"] is False
    assert results["inconsistent"]["n"] == 4


def test_score_fails_closed_for_missing_responses_and_undefined_alpha():
    missing = score({"coder": {}}, {"item-1": {"V1.1"}})
    undefined = score({"coder": {"item-1": set()}}, {"item-1": set()})

    assert missing == {"coder": {"alpha": None, "n": 0, "passed": False}}
    assert undefined == {"coder": {"alpha": None, "n": 1, "passed": False}}
