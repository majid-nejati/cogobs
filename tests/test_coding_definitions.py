import csv

import pytest

from cogobs.coding import near_miss, write_sheet
from cogobs.taxonomy.loader import Taxonomy


@pytest.fixture
def taxonomy():
    return Taxonomy(
        {
            "V1": {
                "dims": {},
                "sub": {
                    "V1.1": {
                        "def": "First vector",
                        "fa": ["نمونهٔ مثبت اول", "نمونهٔ مثبت دوم"],
                        "ar": ["مثال أول"],
                        "en": ["positive example one", "positive example two"],
                    },
                    "V1.2": {
                        "def": "Sibling vector",
                        "fa": ["نمونهٔ خواهر"],
                        "ar": ["مثال أخت"],
                        "en": ["sibling example"],
                    },
                },
            }
        }
    )


def test_near_miss_uses_first_sibling_exemplar(taxonomy):
    assert near_miss(taxonomy, "V1.1", "en") == "sibling example"
    assert near_miss(taxonomy, "V1.2", "fa") == "نمونهٔ مثبت اول"


def test_definition_sheet_uses_first_examples_and_preserves_existing_file(
    taxonomy, tmp_path
):
    destination = tmp_path / "nested" / "definitions.csv"

    assert write_sheet(taxonomy, ["V1"], ["en"], destination) == 2
    with destination.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    assert rows[0] == {
        "vector": "V1.1",
        "family": "V1",
        "lang": "en",
        "definition": "First vector",
        "positive": "positive example one",
        "near_miss": "sibling example",
    }

    with pytest.raises(FileExistsError):
        write_sheet(taxonomy, ["V1"], ["en"], destination)


def test_near_miss_is_empty_when_family_has_no_sibling():
    taxonomy = Taxonomy(
        {
            "V1": {
                "dims": {},
                "sub": {
                    "V1.1": {
                        "def": "Only vector",
                        "fa": ["نمونه"],
                        "ar": ["مثال"],
                        "en": ["example"],
                    }
                },
            }
        }
    )

    assert near_miss(taxonomy, "V1.1", "en") == ""
