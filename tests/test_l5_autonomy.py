from cogobs.l5.autonomy import build


def trap(op="o1", vec="V3.1", ev="E4", langs=("fa",)):
    return {
        "operation_id": op,
        "gate_clean": True,
        "evidence": ev,
        "ready_vectors": [vec],
        "langs": list(langs),
    }


def upg(level, _op):
    return level


def test_blocked_without_e4():
    claims = build(
        [trap("o1", ev="E3"), trap("o2", ev="E3")], set(), "fa", upg
    )
    assert claims[0].blocked_by


def test_clean_with_e4():
    assert (
        build([trap("o1"), trap("o2")], set(), "fa", upg)[0].blocked_by
        is None
    )


def test_other_family_excluded():
    assert (
        build([trap("o1", "V5.1"), trap("o2", "V5.1")], set(), "fa", upg)
        == []
    )


def test_hidden_excluded():
    assert build([trap("o1"), trap("o2")], {"V3.1"}, "fa", upg) == []


def test_needs_two_ops():
    assert build([trap()], set(), "fa", upg) == []
