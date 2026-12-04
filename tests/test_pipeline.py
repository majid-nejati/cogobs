import json

from cogobs.calib import select_thresholds
from cogobs.calib.isotonic import IsotonicCalibrator
from cogobs.config import load, thresholds_for
from cogobs.eval import bootstrap_alpha, family_eval, threshold_sweep
from cogobs.l1 import deduplicate, extract_units
from cogobs.l2.cascade import Cascade
from cogobs.l2.embed import AnchorEmbedder
from cogobs.l2.gates import Gate, GateBoard
from cogobs.l2.knn import Neighbor
from cogobs.l2.rules import apply
from cogobs.l3 import cooccurrence_edges, group_windows
from cogobs.ops import load_state, save_state, select_mode
from cogobs.taxonomy.loader import Taxonomy
from cogobs.xling import link_by_vector


def test_threshold_modes_support_per_language_overrides():
    config = load("config/dev.yaml")
    config["abstain"]["per_lang"] = {"fa": {"floor": 0.2, "ceiling": 0.8}}

    assert thresholds_for(config, "fa", "surge") == (0.08, 0.68)
    assert thresholds_for(config, "en", "normal") == (0.3, 0.7)


def test_anchor_embedder_accepts_list_exemplars():
    taxonomy = Taxonomy(
        {
            "V1": {
                "dims": {},
                "sub": {
                    "V1.1": {
                        "def": "example",
                        "fa": ["یک نمونه"],
                        "ar": ["مثال"],
                        "en": ["an example"],
                    }
                },
            }
        }
    )
    embedder = AnchorEmbedder(taxonomy)

    assert len(embedder.embed("fa", "یک نمونه")) == 1
    assert embedder.embed("fa", "یک نمونه")[0] > 0


def test_rule_order_is_stable_and_matching_is_case_insensitive():
    hits = apply("EVERY 11 MINUTES")

    assert [hit.vector for hit in hits] == ["V1.1", "V13.2"]


def test_family_gate_inheritance_and_exact_vector_override():
    board = GateBoard(
        [
            Gate(
                "V1",
                "fa",
                alpha=0.6,
                ci_low=0.5,
                ci_high=0.7,
                support=20,
            ),
            Gate(
                "V1",
                "fa",
                alpha=0.9,
                ci_low=0.8,
                ci_high=0.95,
                scope="vector",
                vector="V1.1",
                support=20,
            ),
        ]
    )

    assert board.resolve("V1.1", "fa") == ("open", "exact")
    assert board.resolve("V1.2", "fa") == ("closed", "inherited")
    assert board.product_ready("V1.1", "fa")
    assert not board.product_ready("V1.2", "fa")
    assert board.closed_families("fa") == {"V1"}
    assert board.state("V2.1", "fa") == "unverified"
    assert board.allows("V2.1", "fa")
    assert GateBoard([Gate("V1.4", "fa", alpha=0.9)]).state("V1.4", "fa") == "unverified"
    assert GateBoard(
        [Gate("V1", "fa", alpha=0.9, support=20)]
    ).state("V1.6", "fa") == "edge"


def test_unverified_candidate_is_displayed_but_not_product_ready():
    class EmptyKNN:
        def top(self, _lang, _text, k):
            assert _lang == "en"
            assert _text == "everyone says"
            assert k in (3, 4)
            return [Neighbor("V8.1", 0.8)]

    class NoopLLM:
        def classify(self, _lang, _text, _candidates):
            assert _lang == "en"
            assert _text == "everyone says"
            return dict.fromkeys(_candidates, 0.0)

    calibrator = IsotonicCalibrator({"V8|en": [[0.0, 0.0], [1.0, 1.0]]})
    cascade = Cascade(
        EmptyKNN(), NoopLLM(), calibrator, GateBoard(), 0.3, 0.7
    )

    codings = cascade.code("en", "everyone says")
    coding = codings[0]
    assert coding.vector == "V8.1"
    assert coding.p_raw == 0.88
    assert coding.strong
    assert not coding.abstained
    assert coding.gate_source == "none"
    assert coding.visible
    assert coding.gate == "unverified"
    assert all(coding.visible for coding in codings)
    record = cascade.as_record("doc-1", "en", "everyone says")
    assert record["accepted"] == ["V8.1"]
    assert record["product_ready"] == []


def test_inherited_open_gate_is_visible_but_not_product_ready():
    class EmptyKNN:
        def top(self, _lang, _text, k):
            return [Neighbor("V8.1", 0.8)]

    class NoopLLM:
        def classify(self, _lang, _text, candidates):
            return dict.fromkeys(candidates, 0.0)

    gates = GateBoard(
        [Gate("V8", "en", alpha=0.9, ci_low=0.8, support=20)]
    )
    calibrator = IsotonicCalibrator({"V8|en": [[0.0, 0.0], [1.0, 1.0]]})
    cascade = Cascade(
        EmptyKNN(), NoopLLM(), calibrator, gates, 0.3, 0.7
    )

    record = cascade.as_record("doc-1", "en", "everyone says")
    coding = record["codings"][0]

    assert coding["visible"]
    assert coding["gate"] == "open"
    assert coding["gate_source"] == "inherited"
    assert record["accepted"] == ["V8.1"]
    assert record["strong"] == ["V8.1"]
    assert record["product_ready"] == []


def test_cascade_marks_only_candidates_with_closed_exact_gates_hidden():
    class EmptyKNN:
        def top(self, _lang, _text, k):
            return [Neighbor("V1.1", 0.8), Neighbor("V13.2", 0.8)]

    class NoopLLM:
        def classify(self, _lang, _text, candidates):
            return dict.fromkeys(candidates, 0.0)

    gates = GateBoard(
        [
            Gate(
                "V1",
                "en",
                alpha=0.4,
                ci_low=0.3,
                scope="vector",
                vector="V1.1",
                support=20,
            ),
            Gate("V13", "en", alpha=0.9, ci_low=0.8, support=20),
        ]
    )
    calibrator = IsotonicCalibrator(
        {
            "V1|en": [[0.0, 0.0], [1.0, 1.0]],
            "V13|en": [[0.0, 0.0], [1.0, 1.0]],
        }
    )
    cascade = Cascade(
        EmptyKNN(), NoopLLM(), calibrator, gates, 0.3, 0.7
    )

    codings = cascade.code("en", "EVERY 11 MINUTES")

    assert [coding.vector for coding in codings] == ["V1.1", "V13.2"]
    assert not codings[0].visible
    assert codings[1].gate == "open"
    assert codings[1].gate_source == "inherited"
    assert codings[1].visible
    assert [coding.family for coding in codings if not coding.visible] == ["V1"]
    record = cascade.as_record("doc-2", "en", "EVERY 11 MINUTES")
    assert record["hidden"] == ["V1.1"]
    assert record["gated_out"] == ["V1"]
    assert record["accepted"] == ["V13.2"]


def test_gate_board_reads_explicit_unverified_state(tmp_path):
    gate_path = tmp_path / "gates.json"
    gate_path.write_text(
        json.dumps({"gates": [{"vector": "V1.1", "lang": "fa", "state": "unverified"}]}),
        encoding="utf-8",
    )

    assert GateBoard.from_file(gate_path).state("V1.1", "fa") == "unverified"


def test_gate_board_loads_family_records_and_prefers_exact_vector(tmp_path):
    gate_path = tmp_path / "gates.json"
    gate_path.write_text(
        json.dumps(
            {
                "V1|fa": {
                    "family": "V1",
                    "lang": "fa",
                    "alpha": 0.9,
                    "ci": [0.8, 0.95],
                    "support": 20,
                    "state": "open",
                },
                "V1.1|fa": {
                    "family": "V1",
                    "vector": "V1.1",
                    "scope": "vector",
                    "lang": "fa",
                    "alpha": 0.9,
                    "ci": [0.6, 0.95],
                    "support": 20,
                    "state": "edge",
                },
            }
        ),
        encoding="utf-8",
    )

    board = GateBoard.from_file(gate_path)

    assert board.resolve("V1.1", "fa") == ("edge", "exact")
    assert board.resolve("V1.2", "fa") == ("open", "inherited")


def test_l1_deduplicates_normalized_text_and_extracts_units():
    documents, duplicates = deduplicate(
        [
            {"id": "a", "lang": "fa", "text": "سلام"},
            {"id": "b", "lang": "fa", "text": "  سلام  "},
        ]
    )

    assert [document["id"] for document in documents] == ["a"]
    assert duplicates == {"b": "a"}
    assert extract_units(
        {"id": "doc", "lang": "en", "text": "First sentence. Second sentence!"}
    ) == [
        {"id": "doc:0", "doc_id": "doc", "lang": "en", "text": "First sentence."},
        {"id": "doc:1", "doc_id": "doc", "lang": "en", "text": "Second sentence!"},
    ]


def test_l3_edge_requires_supporting_distinct_documents():
    documents = [
        {"id": "a", "vectors": ["V1.1", "V2.1"]},
        {"id": "b", "vectors": ["V1.1", "V2.1"]},
        {"id": "c", "vectors": []},
    ]

    edges = cooccurrence_edges(
        documents,
        min_docs=2,
        boot=100,
        min_boot_valid=20,
    )
    assert edges == [
        {
            "source": "V1.1",
            "target": "V2.1",
            "docs": 2,
            "lift": 1.5,
            "antagonism": 0.0,
            "ci_low": 1.0,
            "ci_high": 3.0,
            "boot_valid": 99,
        }
    ]
    assert edges == cooccurrence_edges(
        documents,
        min_docs=2,
        boot=100,
        min_boot_valid=20,
    )
    assert cooccurrence_edges(
        documents,
        min_docs=2,
        boot=100,
        min_boot_valid=100,
    ) == []


def test_windowing_and_family_metrics_are_deterministic():
    windows = group_windows(
        [
            {"id": "late", "timestamp": "2026-01-01T07:00:00Z"},
            {"id": "early", "timestamp": "2026-01-01T00:00:00Z"},
        ],
        window_hours=6,
    )
    assert [[document["id"] for document in window] for window in windows] == [
        ["early"],
        ["late"],
    ]

    assert family_eval({}, {"unit": {"V1"}})["V1"]["f1"] == 0.0
    assert bootstrap_alpha([["a", "a"], ["b", "b"]], iterations=20)["valid"] > 0
    assert threshold_sweep([(0.9, True)])[0]["coverage"] == 1.0


def test_alpha_bootstrap_rejects_non_integer_iterations():
    import pytest

    with pytest.raises(ValueError, match="positive integer"):
        bootstrap_alpha([["a", "b"]], iterations=1.5)


def test_calibration_sweep_and_triage_state(tmp_path):
    costs = {"c_fp": 1.0, "c_fn": 6.0, "c_queue": 0.4}
    selected = select_thresholds(
        [(0.1, False), (0.9, True)], costs, candidates=[(0.2, 0.8)]
    )
    assert selected == {"floor": 0.2, "ceiling": 0.8}

    config = load("config/dev.yaml")
    assert select_mode(config, 0) == "calm"
    assert select_mode(config, 200) == "surge"

    state_path = tmp_path / "state.json"
    save_state(state_path, {"mode": "surge", "queue_size": 200})
    assert load_state(state_path)["mode"] == "surge"


def test_cross_language_linking_deduplicates_units():
    linked = link_by_vector(
        [
            {"vector": "V1.1", "lang": "fa", "unit_id": "u1"},
            {"vector": "V1.1", "lang": "fa", "unit_id": "u1"},
            {"vector": "V1.1", "lang": "en", "unit_id": "u2"},
        ]
    )

    assert linked == {"V1.1": {"en": ["u2"], "fa": ["u1"]}}
