from cogobs.l5.profile import build


def trap(op="o1", vectors=None, *, clean=True, langs=("fa",), evidence="E1"):
    return {
        "operation_id": op,
        "ready_vectors": vectors or ["V12.2"],
        "gate_clean": clean,
        "langs": list(langs),
        "evidence": evidence,
    }


def test_builds_claim_for_high_u_vector():
    claims = build(
        [trap()],
        set(),
        {"V12.2": {"u": 0.9, "n": 20}},
        "fa",
        0.5,
    )
    assert len(claims) == 1
    assert claims[0].vectors == ["V12.2"]
    assert "V12.2" in claims[0].text
    assert claims[0].claim_id.endswith("_fa")


def test_skips_low_uncertainty_and_hidden():
    claims = build(
        [trap(vectors=["V12.2", "V4.1", "V5.1"])],
        {"V4.1"},
        {
            "V12.2": {"u": 0.2, "n": 20},
            "V4.1": {"u": 0.9, "n": 20},
            "V5.1": {"u": 0.9, "n": 20},
        },
        "fa",
        0.5,
    )
    assert claims == []


def test_dedupes_vector_across_traps():
    claims = build(
        [trap("o1"), trap("o2")],
        set(),
        {"V12.2": {"u": 0.9, "n": 20}},
        "fa",
        0.5,
    )
    assert len(claims) == 1
    assert claims[0].operation_ids == ["o1"]


def test_marks_e0_as_blocked():
    claim = build(
        [trap(evidence="E0")],
        set(),
        {"V12.2": {"u": 0.9, "n": 20}},
        "fa",
        0.5,
    )[0]
    assert claim.blocked_by == "تنها شاهد E0"
