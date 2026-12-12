from pathlib import Path

from cogobs.l5.product import BANNER, Claim, Product, digest, evaluate, new_id


def _claim(**overrides) -> Claim:
    base = {
        "claim_id": "c1",
        "text": "ادعا",
        "archetype": "A",
        "vectors": ["V5.1"],
        "operation_ids": ["op_a", "op_b"],
        "evidence": "E1",
        "gate_clean": True,
    }
    base.update(overrides)
    return Claim(**base)


def test_new_id_is_prefixed():
    assert new_id("map").startswith("map_")
    assert new_id("map") != new_id("map")


def test_digest_hashes_file_bytes(tmp_path: Path):
    path = tmp_path / "artifact.bin"
    path.write_bytes(b"hello")
    assert len(digest(path)) == 16
    assert digest(path) == digest(str(path))


def test_evaluate_blocks_without_claims():
    product = Product("map_1", "map", ["fa"], "E1")
    result = evaluate(product)
    assert result.status == "blocked"
    assert result.stopped_at == "هیچ ادعای واجدی نیست"


def test_evaluate_publishes_when_all_claims_meet_requirement():
    product = Product(
        "map_1",
        "map",
        ["fa"],
        "E1",
        claims=[_claim(), _claim(claim_id="c2", evidence="E1")],
    )
    result = evaluate(product)
    assert result.status == "published"
    assert result.stopped_at is None


def test_evaluate_partial_when_claim_is_weak():
    product = Product(
        "map_1",
        "map",
        ["fa"],
        "E1",
        claims=[
            _claim(),
            _claim(claim_id="c2", evidence="E0"),
            _claim(claim_id="c3", blocked_by="gate"),
        ],
    )
    result = evaluate(product)
    assert result.status == "partial"
    assert "2 ادعا زیر E1" in result.stopped_at


def test_as_dict_includes_banner():
    product = Product("map_1", "map", ["fa"], "E1", claims=[_claim()])
    payload = product.as_dict()
    assert payload["banner"] == BANNER
    assert payload["claims"][0]["claim_id"] == "c1"
