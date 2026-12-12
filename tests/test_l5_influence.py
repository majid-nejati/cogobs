from cogobs.l5.influence import build


def trap(op="o1", vec="V5.1", ev="E2", langs=("fa",)):
    return {
        "operation_id": op,
        "gate_clean": True,
        "evidence": ev,
        "ready_vectors": [vec],
        "langs": list(langs),
    }


def upg(level, _op):
    return level


def test_blocked_without_e2():
    claims = build(
        [trap("o1", ev="E1"), trap("o2", ev="E1")], set(), "fa", upg
    )
    assert claims[0].blocked_by and claims[0].evidence == "E1"


def test_clean_with_e2():
    claims = build([trap("o1"), trap("o2")], set(), "fa", upg)
    assert claims[0].blocked_by is None


def test_upgrade_applied():
    claims = build(
        [trap("o1", ev="E1"), trap("o2", ev="E1")],
        set(),
        "fa",
        lambda level, op: "E2",
    )
    assert claims[0].evidence == "E2" and claims[0].blocked_by is None


def test_needs_two_ops():
    assert build([trap()], set(), "fa", upg) == []


def test_other_family_excluded():
    assert (
        build([trap("o1", "V1.1"), trap("o2", "V1.1")], set(), "fa", upg)
        == []
    )


def test_hidden_excluded():
    assert build([trap("o1"), trap("o2")], {"V5.1"}, "fa", upg) == []
