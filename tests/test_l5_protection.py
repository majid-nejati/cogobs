from cogobs.l5.protection import build


def trap(op="o1", vec="V10.2", ev="E3", langs=("fa",)):
    return {
        "operation_id": op,
        "gate_clean": True,
        "evidence": ev,
        "ready_vectors": [vec],
        "langs": list(langs),
    }


def upg(level, _op):
    return level


def test_blocked_without_e3():
    claims = build(
        [trap("o1", ev="E2"), trap("o2", ev="E2")], set(), "fa", upg
    )
    assert claims[0].blocked_by


def test_clean_with_e3():
    assert (
        build([trap("o1"), trap("o2")], set(), "fa", upg)[0].blocked_by
        is None
    )


def test_other_family_excluded():
    assert (
        build([trap("o1", "V5.1"), trap("o2", "V5.1")], set(), "fa", upg)
        == []
    )


def test_needs_two_ops():
    assert build([trap()], set(), "fa", upg) == []
