from cogobs.l5.influence import build
from cogobs.l5.product import MIN_OPS_PER_CLAIM


def trap(op, *, vectors=None, evidence="E1", langs=("fa",), clean=True):
    return {
        "operation_id": op,
        "ready_vectors": vectors or ["V5.1"],
        "evidence": evidence,
        "langs": list(langs),
        "gate_clean": clean,
    }


def identity_upg(level: str, _op_id: str) -> str:
    return level


def to_e2(level: str, _op_id: str) -> str:
    return "E2" if level == "E1" else level


def test_builds_claim_when_ops_and_e2_met():
    traps = [trap(f"o{i}") for i in range(MIN_OPS_PER_CLAIM)]
    claims = build(traps, set(), "fa", to_e2)
    assert len(claims) == 1
    assert claims[0].evidence == "E2"
    assert claims[0].blocked_by is None
    assert "هیجان" in claims[0].text


def test_blocks_without_exposure_upgrade():
    traps = [trap(f"o{i}") for i in range(MIN_OPS_PER_CLAIM)]
    claim = build(traps, set(), "fa", identity_upg)[0]
    assert claim.evidence == "E1"
    assert claim.blocked_by == "بدون دادهٔ مواجهه (E2)"


def test_skips_when_too_few_operations():
    assert build([trap("o1")], set(), "fa", to_e2) == []


def test_skips_hidden_vectors_and_other_families():
    traps = [
        trap("o1", vectors=["V5.1", "V7.1"]),
        trap("o2", vectors=["V5.1"]),
    ]
    claims = build(traps, {"V5.1"}, "fa", to_e2)
    assert claims == []
