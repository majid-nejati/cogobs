import json

from cogobs.calib import select_thresholds
from cogobs.config import load, thresholds_for
from cogobs.eval import bootstrap_alpha, family_eval, threshold_sweep
from cogobs.l1 import deduplicate, extract_units
from cogobs.l2.cascade import Cascade
from cogobs.l2.embed import AnchorEmbedder
from cogobs.l2.gates import Gate, GateBoard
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


def test_unverified_or_edge_gate_does_not_allow_predictions():
    board = GateBoard(
        [
            Gate(
                "V1.1", "fa", alpha=0.9, ci_low=0.6, ci_high=0.95, u_p_given_v=0.9
            ),
            Gate(
                "V1.2", "fa", alpha=0.9, ci_low=0.8, ci_high=0.95, u_p_given_v=0.9
            ),
        ]
    )

    assert board.state("V1.1", "fa") == "edge"
    assert not board.allows("V1.1", "fa")
    assert board.allows("V1.2", "fa")
    assert board.state("V1.3", "fa") == "unverified"
    assert not board.allows("V1.3", "fa")
    assert GateBoard([Gate("V1.4", "fa", alpha=0.9)]).state("V1.4", "fa") == "unverified"
    assert GateBoard(
        [Gate("V1.5", "fa", alpha=0.9, ci_low=0.8, u_p_given_v=0.6)]
    ).state("V1.5", "fa") == "closed"
    assert GateBoard(
        [Gate("V1.6", "fa", alpha=0.9, u_p_given_v=0.9)]
    ).state("V1.6", "fa") == "unverified"


def test_cascade_keeps_unverified_candidates_unaccepted():
    class EmptyKNN:
        def top(self, _lang, _text, k):
            assert _lang == "en"
            assert _text == "everyone says"
            assert k == 5
            return []

    class NoopLLM:
        def classify(self, _lang, _text, _candidates):
            assert _lang == "en"
            assert _text == "everyone says"
            return dict.fromkeys(_candidates, 0.0)

    cascade = Cascade(EmptyKNN(), NoopLLM(), GateBoard(), load("config/dev.yaml"))

    coding = cascade.classify("en", "everyone says")[0]
    assert coding.vector == "V8.1"
    assert coding.decision == "positive"
    assert coding.gate_state == "unverified"


def test_gate_board_reads_explicit_unverified_state(tmp_path):
    gate_path = tmp_path / "gates.json"
    gate_path.write_text(
        json.dumps({"gates": [{"vector": "V1.1", "lang": "fa", "state": "unverified"}]}),
        encoding="utf-8",
    )

    assert GateBoard.from_file(gate_path).state("V1.1", "fa") == "unverified"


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

    assert cooccurrence_edges(documents, min_docs=2) == [
        {
            "source": "V1.1",
            "target": "V2.1",
            "docs": 2,
            "lift": 1.5,
            "antagonism": 0.0,
        }
    ]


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
