from cogobs.l5.map import build, eligible


def trap(op="o1", arch="sunk_cost_lock", ev="E1", clean=True, langs=None):
    return {
        "operation_id": op,
        "archetype": {"archetype": arch},
        "evidence": ev,
        "gate_clean": clean,
        "ready_vectors": ["V12.2"],
        "langs": langs if langs is not None else ["fa"],
    }


def test_needs_two_ops():
    assert build([trap()], set(), "fa") == []


def test_two_ops_produce_claim():
    claims = build([trap("o1"), trap("o2")], set(), "fa")
    assert len(claims) == 1
    assert claims[0].claim_id.endswith("_fa")
    assert "قفل هزینهٔ غرق‌شده" in claims[0].text


def test_weakest_evidence_wins():
    claim = build([trap("o1", ev="E0"), trap("o2", ev="E1")], set(), "fa")[0]
    assert claim.evidence == "E0" and claim.blocked_by


def test_hidden_vectors_excluded():
    assert build([trap("o1"), trap("o2")], {"V12.2"}, "fa") == []


def test_unclean_excluded():
    assert build([trap("o1", clean=False), trap("o2", clean=False)], set(), "fa") == []


def test_unknown_archetype_skipped():
    assert build([trap("o1", arch="x"), trap("o2", arch="x")], set(), "fa") == []


def test_other_language_excluded():
    assert build(
        [trap("o1", langs=["ar"]), trap("o2", langs=["ar"])],
        set(),
        "fa",
    ) == []


def test_english_text_selected():
    claim = build(
        [
            trap("o1", langs=["en"]),
            trap("o2", langs=["en"]),
        ],
        set(),
        "en",
    )[0]
    assert "sunk-cost lock" in claim.text


def test_eligible_requires_matching_lang():
    assert eligible(trap(langs=["fa"]), "fa")
    assert not eligible(trap(langs=["ar"]), "fa")
