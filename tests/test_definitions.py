import csv

from cogobs.coding.definitions import near_miss, write_sheet
from cogobs.taxonomy.loader import load


def test_demo_vector_has_no_near_miss():
    taxonomy = load()
    vector = taxonomy.get("demo.example")

    assert near_miss(taxonomy, vector.id, "fa") == ""


def test_sheet_rows_match_available_vectors_and_languages(tmp_path):
    taxonomy = load()
    family = taxonomy.families()[0]
    languages = ["fa", "en"]
    output = tmp_path / "definitions.csv"

    expected_rows = len(taxonomy.in_family(family)) * len(languages)
    assert write_sheet(taxonomy, [family], languages, str(output)) == expected_rows

    with output.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    assert len(rows) == expected_rows
