from cogobs.taxonomy.loader import Taxonomy
from tools.decide_gates import build_decisions

TAX = Taxonomy(
    {
        "V5": {
            "dims": {"d": "demo"},
            "sub": {
                "V5.1": {
                    "def": "Vector one",
                    "fa": ["یک"],
                    "ar": ["واحد"],
                    "en": ["one"],
                },
                "V5.2": {
                    "def": "Vector two",
                    "fa": ["دو"],
                    "ar": ["اثنان"],
                    "en": ["two"],
                },
            },
        }
    }
)

ALPHA = {
    "V5|fa": {
        "family": "V5",
        "lang": "fa",
        "alpha": 0.85,
        "ci_low": 0.78,
        "ci_high": 0.91,
        "state": "open",
        "n_units": 40,
    }
}
EVAL = {"V5|fa": {"usable": True, "f1": 0.8, "support": 40}}


def test_family_cell_fans_out_to_vectors():
    gates = build_decisions(ALPHA, EVAL, 15, TAX)
    vectors = [g["vector"] for g in gates.values() if g["scope"] == "vector"]
    assert set(vectors) == {v.id for v in TAX.in_family("V5")}


def test_fanout_marked_derived():
    gates = build_decisions(ALPHA, EVAL, 15, TAX)
    derived = [g for g in gates.values() if g["scope"] == "vector"]
    assert all(g["derived"] == "family" for g in derived)


def test_exact_vector_cell_not_overwritten():
    alpha = {
        **ALPHA,
        "V5.1|fa": {
            "family": "V5",
            "lang": "fa",
            "vector": "V5.1",
            "scope": "vector",
            "alpha": 0.95,
            "ci_low": 0.9,
            "ci_high": 0.98,
            "state": "open",
            "n_units": 40,
        },
    }
    gates = build_decisions(alpha, {**EVAL, "V5.1|fa": EVAL["V5|fa"]}, 15, TAX)
    assert gates["V5.1|fa"].get("derived") is None
    assert gates["V5.1|fa"]["alpha"] == 0.95


def test_no_fanout_for_vector_cells_only():
    alpha = {
        "V5.1|fa": {
            "family": "V5",
            "lang": "fa",
            "vector": "V5.1",
            "scope": "vector",
            "alpha": 0.9,
            "ci_low": 0.85,
            "ci_high": 0.95,
            "state": "open",
            "n_units": 40,
        }
    }
    gates = build_decisions(alpha, {"V5.1|fa": EVAL["V5|fa"]}, 15, TAX)
    assert list(gates) == ["V5.1|fa"]
