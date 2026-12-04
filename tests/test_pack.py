from cogobs.coding.pack import Task, build_tasks, coverage

DOCS = [
    {
        "id": f"{family}{lang}{index}",
        "lang": lang,
        "body": f"متن {family}{lang}{index}",
        "vectors": [f"{family}.1"],
    }
    for family in ("V1", "V4", "V5")
    for lang in ("fa", "ar", "en")
    for index in range(50)
]


def test_task_has_no_vectors():
    assert "vectors" not in Task.__dataclass_fields__


def test_cells_are_family_lang():
    tasks = build_tasks(DOCS, ["V1", "V4"], ["fa", "ar"])

    assert len(coverage(tasks)) == 4


def test_calib_present():
    tasks = build_tasks(DOCS, ["V1"], ["fa"])

    assert any(task.round == "calib" for task in tasks)


def test_deterministic():
    first = build_tasks(DOCS, ["V1"], ["fa"])
    second = build_tasks(DOCS, ["V1"], ["fa"])

    assert [task.item_id for task in first] == [task.item_id for task in second]


def test_lang_preserved():
    tasks = build_tasks(DOCS, ["V1"], ["ar"])

    assert {task.lang for task in tasks} == {"ar"}


def test_small_pool():
    assert build_tasks(DOCS[:2], ["V1"], ["fa"])
