import csv
import json

import pytest

from cogobs.taxonomy.loader import Taxonomy
from tools.adjudicate import build_adjudication
from tools.build_gold_coding import build_gold
from tools.ingest_coding import ingest


@pytest.fixture
def taxonomy():
    return Taxonomy(
        {
            "V1": {
                "dims": {},
                "sub": {
                    "V1.1": {
                        "def": "First vector",
                        "fa": ["مثال"],
                        "ar": ["مثال"],
                        "en": ["example"],
                    },
                    "V1.2": {
                        "def": "Second vector",
                        "fa": ["نمونه"],
                        "ar": ["نموذج"],
                        "en": ["sample"],
                    },
                },
            }
        }
    )


def _write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def test_ingest_keeps_only_passed_and_active_coders(tmp_path, taxonomy):
    items_path = tmp_path / "items.csv"
    _write_csv(
        items_path,
        ["item_id", "round", "lang", "family", "text"],
        [
            {
                "item_id": f"main-{index}",
                "round": "main",
                "lang": "en",
                "family": "V1",
                "text": f"Text {index}",
            }
            for index in range(10)
        ],
    )
    passed_path = tmp_path / "passed.json"
    passed_path.write_text(json.dumps(["coder-a", "coder-b"]), encoding="utf-8")
    response_path = tmp_path / "main.csv"
    _write_csv(
        response_path,
        ["item_id", "coder_id", "vectors", "confidence", "seconds"],
        [
            {
                "item_id": f"main-{index}",
                "coder_id": coder,
                "vectors": "V1.1",
                "confidence": "",
                "seconds": "",
            }
            for coder in ("coder-a", "coder-b", "rejected")
            for index in range(10)
        ],
    )

    stats, keep, errors, skipped = ingest(
        [response_path], items_path, passed_path, taxonomy
    )

    assert not errors
    assert skipped == ["rejected"]
    assert set(keep) == {"coder-a", "coder-b"}
    assert all(stats[coder]["agreement"] == 1 for coder in keep)
    assert all(len(rows) == 10 for rows in keep.values())


def test_ingest_reports_and_filters_unknown_vectors(tmp_path, taxonomy):
    items_path = tmp_path / "items.csv"
    _write_csv(
        items_path,
        ["item_id", "round", "lang", "family"],
        [
            {
                "item_id": f"main-{index}",
                "round": "main",
                "lang": "en",
                "family": "V1",
            }
            for index in range(10)
        ],
    )
    passed_path = tmp_path / "passed.json"
    passed_path.write_text(json.dumps(["coder"]), encoding="utf-8")
    response_path = tmp_path / "answers.csv"
    _write_csv(
        response_path,
        ["item_id", "coder_id", "vectors"],
        [
            {
                "item_id": f"main-{index}",
                "coder_id": "coder",
                "vectors": "V1.1;UNKNOWN" if index == 0 else "V1.1",
            }
            for index in range(10)
        ],
    )

    stats, keep, errors, _ = ingest(
        [response_path], items_path, passed_path, taxonomy
    )

    assert len(errors) == 1
    assert "unknown vectors" in errors[0]
    assert stats["coder"]["n_items"] == 10
    assert keep["coder"]["main-0"] == {"V1.1"}


def test_adjudicate_exports_only_disagreements_and_protects_manual_file(tmp_path):
    source_path = tmp_path / "coding_main.csv"
    _write_csv(
        source_path,
        ["item_id", "lang", "coder_id", "vectors"],
        [
            {"item_id": "agree", "lang": "en", "coder_id": "a", "vectors": "V1.1"},
            {"item_id": "agree", "lang": "en", "coder_id": "b", "vectors": "V1.1"},
            {"item_id": "disagree", "lang": "fa", "coder_id": "a", "vectors": ""},
            {"item_id": "disagree", "lang": "fa", "coder_id": "b", "vectors": "V1.1"},
        ],
    )
    output_path = tmp_path / "adjudication.csv"

    assert build_adjudication(source_path, output_path) == 1
    with output_path.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    assert rows == [
        {
            "item_id": "disagree",
            "lang": "fa",
            "codings": "— || V1.1",
            "final": "",
        }
    ]
    with pytest.raises(FileExistsError):
        build_adjudication(source_path, output_path)


def test_build_gold_reads_only_final_values_and_validates_vectors(
    tmp_path, taxonomy
):
    source_path = tmp_path / "adjudication.csv"
    _write_csv(
        source_path,
        ["item_id", "lang", "codings", "final"],
        [
            {"item_id": "unresolved", "lang": "en", "codings": "V1.1 || V1.2", "final": ""},
            {"item_id": "resolved", "lang": "fa", "codings": "V1.1 || V1.2", "final": "V1.2"},
        ],
    )
    output_path = tmp_path / "coding_gold.json"

    gold = build_gold(source_path, output_path, taxonomy)

    assert gold == {"resolved": {"lang": "fa", "vectors": ["V1.2"]}}
    assert json.loads(output_path.read_text(encoding="utf-8")) == gold


def test_build_gold_rejects_unknown_vectors(tmp_path, taxonomy):
    source_path = tmp_path / "adjudication.csv"
    _write_csv(
        source_path,
        ["item_id", "lang", "final"],
        [{"item_id": "resolved", "lang": "en", "final": "UNKNOWN"}],
    )

    with pytest.raises(ValueError, match="unknown vectors"):
        build_gold(source_path, tmp_path / "gold.json", taxonomy)
