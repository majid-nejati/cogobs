import csv

import pytest

from cogobs.taxonomy.loader import Taxonomy
from tools.close_gates import close_gates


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


def test_close_gates_reports_family_language_evidence_and_unverified_cells(
    tmp_path, taxonomy
):
    items_path = tmp_path / "items.csv"
    items = [
        {
            "item_id": f"en-{index}",
            "round": "main",
            "lang": "en",
            "family": "V1",
        }
        for index in range(20)
    ] + [
        {
            "item_id": f"fa-{index}",
            "round": "main",
            "lang": "fa",
            "family": "V1",
        }
        for index in range(19)
    ] + [
        {
            "item_id": f"ar-{index}",
            "round": "main",
            "lang": "ar",
            "family": "V1",
        }
        for index in range(20)
    ]
    _write_csv(items_path, ["item_id", "round", "lang", "family"], items)

    coding_path = tmp_path / "coding_main.csv"
    responses = []
    for index in range(20):
        vector = "V1.1" if index < 10 else "V1.2"
        for coder in ("a", "b"):
            responses.append(
                {
                    "item_id": f"en-{index}",
                    "lang": "en",
                    "coder_id": coder,
                    "vectors": vector,
                }
            )
    for index in range(19):
        for coder in ("a", "b"):
            responses.append(
                {
                    "item_id": f"fa-{index}",
                    "lang": "fa",
                    "coder_id": coder,
                    "vectors": "V1.1" if index % 2 == 0 else "V1.2",
                }
            )
    for index in range(20):
        responses.append(
            {
                "item_id": f"ar-{index}",
                "lang": "ar",
                "coder_id": "only-coder",
                "vectors": "V1.1" if index % 2 == 0 else "V1.2",
            }
        )
    _write_csv(
        coding_path,
        ["item_id", "lang", "coder_id", "vectors"],
        responses,
    )

    result = close_gates(
        items_path,
        coding_path,
        taxonomy,
        ["fa", "ar", "en"],
        iterations=100,
        seed=3,
    )

    assert result["V1|en"]["n_units"] == 20
    assert result["V1|en"]["n_coders"] == 2
    assert result["V1|en"]["alpha"] == 1
    assert result["V1|en"]["state"] == "open"
    assert result["V1|fa"]["n_units"] == 19
    assert result["V1|fa"]["state"] == "unverified"
    assert result["V1|ar"]["n_units"] == 0
    assert result["V1|ar"]["n_coders"] == 1
    assert result["V1|ar"]["state"] == "unverified"


def test_close_gates_rejects_vectors_from_another_family(tmp_path, taxonomy):
    items_path = tmp_path / "items.csv"
    _write_csv(
        items_path,
        ["item_id", "round", "lang", "family"],
        [{"item_id": "item-1", "round": "main", "lang": "en", "family": "V1"}],
    )
    coding_path = tmp_path / "coding.csv"
    _write_csv(
        coding_path,
        ["item_id", "lang", "coder_id", "vectors"],
        [{"item_id": "item-1", "lang": "en", "coder_id": "a", "vectors": "UNKNOWN"}],
    )

    with pytest.raises(ValueError, match="unknown vectors"):
        close_gates(items_path, coding_path, taxonomy, ["en"], iterations=2)
