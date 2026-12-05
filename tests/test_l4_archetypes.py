from cogobs.l4.archetypes import match


def test_exact_signature_matches_archetype():
    assert match({"V5.1", "V8.1"}) == {
        "archetype": "victimhood_consensus",
        "score": 1.0,
    }


def test_below_threshold_returns_no_archetype():
    assert match({"V5.1", "V6.4", "V10.1", "V11.1"}) == {
        "archetype": None,
        "score": 0.2,
    }


def test_empty_signature_has_zero_score():
    assert match(set()) == {"archetype": None, "score": 0.0}


def test_match_sunk_cost():
    assert match({"V12.2", "V12.5"})["archetype"] == "sunk_cost_lock"


def test_no_match_below_threshold():
    assert match({"V1.1"})["archetype"] is None


def test_empty_is_none():
    assert match(set())["archetype"] is None
