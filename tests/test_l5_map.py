from cogobs.l5.map import build


def trap(op="o1", arch="sunk_cost_lock", ev="E1", clean=True, langs=("fa",)):
    return {
        "operation_id": op,
        "archetype": {"archetype": arch},
        "evidence": ev,
        "gate_clean": clean,
        "ready_vectors": ["V12.2"],
        "langs": list(langs),
    }


def test_needs_two_ops():
    assert build([trap()], set(), "fa") == []


def test_two_ops_produce_claim():
    assert len(build([trap("o1"), trap("o2")], set(), "fa")) == 1


def test_weakest_evidence_wins():
    claim = build([trap("o1", ev="E0"), trap("o2")], set(), "fa")[0]
    assert claim.evidence == "E0" and claim.blocked_by


def test_hidden_excluded():
    assert build([trap("o1"), trap("o2")], {"V12.2"}, "fa") == []


def test_unclean_excluded():
    assert build([trap("o1", clean=False), trap("o2", clean=False)], set(), "fa") == []


def test_wrong_lang_excluded():
    assert build([trap("o1"), trap("o2")], set(), "ar") == []


def test_text_in_requested_language():
    claim = build(
        [
            trap("o1", langs=("fa", "ar")),
            trap("o2", langs=("fa", "ar")),
        ],
        set(),
        "ar",
    )[0]
    assert "عمليات" in claim.text


def test_claim_id_carries_lang():
    assert build([trap("o1"), trap("o2")], set(), "fa")[0].claim_id.endswith("_fa")
