from cogobs.l5.map import build


def _trap(operation_id, archetype, *, evidence="E1", gate_clean=True, vectors=None):
    return {
        "operation_id": operation_id,
        "archetype": {"archetype": archetype, "score": 0.5},
        "evidence": evidence,
        "gate_clean": gate_clean,
        "ready_vectors": vectors or ["V5.1", "V8.1"],
    }


def test_build_groups_clean_documented_traps():
    claims = build(
        [
            _trap("op1", "victimhood_consensus"),
            _trap("op2", "victimhood_consensus", evidence="E0"),
            _trap("op3", "victimhood_consensus", gate_clean=False),
            _trap("op4", "victimhood_consensus", evidence="none"),
            _trap("op5", None),
        ],
        set(),
    )

    assert len(claims) == 1
    claim = claims[0]
    assert claim.archetype == "victimhood_consensus"
    assert claim.operation_ids == ["op1", "op2"]
    assert claim.evidence == "E0"
    assert claim.blocked_by == "ضعیف‌ترین عملیات E0"
    assert "2 عملیات" in claim.text


def test_build_skips_groups_below_min_ops():
    assert build([_trap("op1", "sunk_cost_lock")], set()) == []


def test_build_hides_vectors_and_skips_empty():
    claims = build(
        [
            _trap("op1", "botnet_amplified", vectors=["V13.1", "V13.4"]),
            _trap("op2", "botnet_amplified", vectors=["V13.1", "V13.4"]),
        ],
        {"V13.1", "V13.4"},
    )
    assert claims == []
