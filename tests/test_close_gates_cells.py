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


def _run_cell(tmp_path, taxonomy, lang, item_count, coders):
    items_path = tmp_path / "items.csv"
    coding_path = tmp_path / "coding_main.csv"
    items = [
        {
            "item_id": f"{lang}-{index}",
            "round": "main",
            "lang": lang,
            "family": "V1",
        }
        for index in range(item_count)
    ]
    _write_csv(items_path, ["item_id", "round", "lang", "family"], items)
    rows = [
        {
            "item_id": f"{lang}-{index}",
            "lang": lang,
            "coder_id": coder,
            "vectors": "V1.1" if index % 2 == 0 else "V1.2",
        }
        for index in range(item_count)
        for coder in coders
    ]
    _write_csv(coding_path, ["item_id", "lang", "coder_id", "vectors"], rows)

    return close_gates(
        items_path,
        coding_path,
        taxonomy,
        [lang],
        iterations=50,
        seed=7,
    )


def test_cells_are_keyed_by_family_and_language(tmp_path, taxonomy):
    result = _run_cell(tmp_path, taxonomy, "fa", 25, ["coder-a", "coder-b"])

    assert set(result) == {"V1|fa"}
    assert result["V1|fa"]["family"] == "V1"
    assert result["V1|fa"]["lang"] == "fa"


def test_small_cell_is_unverified(tmp_path, taxonomy):
    result = _run_cell(tmp_path, taxonomy, "ar", 5, ["coder-a", "coder-b"])

    assert result["V1|ar"]["n_units"] == 5
    assert result["V1|ar"]["state"] == "unverified"


def test_single_coder_cell_is_reported_as_unverified(tmp_path, taxonomy):
    result = _run_cell(tmp_path, taxonomy, "en", 30, ["coder-a"])

    assert "V1|en" in result
    assert result["V1|en"]["n_coders"] == 1
    assert result["V1|en"]["n_units"] == 0
    assert result["V1|en"]["state"] == "unverified"
