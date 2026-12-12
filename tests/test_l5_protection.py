from cogobs.l5.protection import build


def trap(op="o1", vec="V10.1", ev="E3", langs=("fa",), clean=True):
    return {
        "operation_id": op,
        "gate_clean": clean,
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
    assert claims[0].blocked_by == "بدون شاهد رفتاری (E3)"
    assert claims[0].evidence == "E2"


def test_clean_with_e3():
    claims = build([trap("o1"), trap("o2")], set(), "fa", upg)
    assert claims[0].blocked_by is None
    assert "مقاومت" in claims[0].text


def test_upgrade_applied():
    claims = build(
        [trap("o1", ev="E2"), trap("o2", ev="E2")],
        set(),
        "fa",
        lambda level, op: "E3",
    )
    assert claims[0].evidence == "E3" and claims[0].blocked_by is None


def test_needs_two_ops():
    assert build([trap()], set(), "fa", upg) == []


def test_other_family_excluded():
    assert (
        build([trap("o1", "V5.1"), trap("o2", "V5.1")], set(), "fa", upg)
        == []
    )


def test_hidden_excluded():
    assert build([trap("o1"), trap("o2")], {"V10.1"}, "fa", upg) == []
