from cogobs.l5.map import build


def trap(op="o1", arch="sunk_cost_lock", ev="E1", clean=True):
    return {
        "operation_id": op,
        "archetype": {"archetype": arch},
        "evidence": ev,
        "gate_clean": clean,
        "ready_vectors": ["V12.2"],
    }


def test_needs_two_ops():
    assert build([trap()], set()) == []


def test_two_ops_produce_claim():
    assert len(build([trap("o1"), trap("o2")], set())) == 1


def test_weakest_evidence_wins():
    claim = build([trap("o1", ev="E0"), trap("o2", ev="E1")], set())[0]
    assert claim.evidence == "E0" and claim.blocked_by


def test_hidden_vectors_excluded():
    assert build([trap("o1"), trap("o2")], {"V12.2"}) == []


def test_unclean_excluded():
    assert build([trap("o1", clean=False), trap("o2", clean=False)], set()) == []


def test_unknown_archetype_skipped():
    assert build([trap("o1", arch="x"), trap("o2", arch="x")], set()) == []
