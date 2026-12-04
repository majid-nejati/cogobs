import pytest

from cogobs.coding.pack import (
    Task,
    build_map,
    build_tasks,
    coverage,
    item_id,
    meets_calibration_threshold,
)


def test_pack_is_seeded_stratified_and_hides_source_ids():
    documents = [
        {
            "id": f"doc-{index}",
            "lang": "fa",
            "body": f"متن شمارهٔ {index}",
            "vectors": ["V1.1", "V1.2"],
        }
        for index in range(45)
    ]

    tasks = build_tasks(documents, ["V1"], ["fa"], seed=17)

    assert tasks == build_tasks(documents, ["V1"], ["fa"], seed=17)
    assert len(tasks) == 42
    assert sum(task.round == "calib" for task in tasks) == 2
    assert sum(task.round == "main" for task in tasks) == 40
    assert coverage(tasks) == {"V1|fa": 42}
    assert all(isinstance(task, Task) and not hasattr(task, "doc_id") for task in tasks)


def test_pack_limits_each_cell_and_assigns_short_cells_to_calibration():
    documents = [
        {"id": f"fa-{index}", "lang": "fa", "body": "متن", "vectors": ["V1.1"]}
        for index in range(2)
    ] + [
        {"id": f"en-{index}", "lang": "en", "body": "text", "vectors": ["V1.1"]}
        for index in range(50)
    ]

    tasks = build_tasks(documents, ["V1"], ["fa", "en"])

    assert coverage(tasks) == {"V1|en": 42, "V1|fa": 2}
    assert all(task.round == "calib" for task in tasks if task.lang == "fa")


def test_item_id_is_stable_and_validates_components():
    assert item_id("doc-1", "V1") == item_id("doc-1", "V1")
    assert item_id("doc-1", "V1").startswith("it_")


def test_build_map_uses_source_ids_and_only_includes_task_family_vectors():
    documents = [
        {
            "id": "doc-a",
            "lang": "fa",
            "body": "same text",
            "vectors": ["V1.1", "V1.2", "V2.1"],
        },
        {
            "id": "doc-b",
            "lang": "fa",
            "body": "same text",
            "vectors": ["V1.2"],
        },
    ]
    tasks = build_tasks(documents, ["V1"], ["fa"], seed=3)

    mapping = build_map(tasks, documents)

    assert len(mapping) == len(tasks)
    assert {
        (value["doc_id"], value["family"], tuple(value["vectors"]))
        for value in mapping.values()
    } == {
        ("doc-a", "V1", ("V1.1", "V1.2")),
        ("doc-b", "V1", ("V1.2",)),
    }


def test_build_map_rejects_missing_document_mapping():
    task = Task("it_missing", "fa", "V1", "text", "calib")

    with pytest.raises(ValueError, match="Could not map source documents"):
        build_map([task], [])


def test_calibration_threshold_is_fail_closed():
    assert not meets_calibration_threshold(None)
    assert not meets_calibration_threshold(0.66)
    assert meets_calibration_threshold(0.67)
    with pytest.raises(ValueError, match="between 0 and 1"):
        meets_calibration_threshold(float("nan"))
