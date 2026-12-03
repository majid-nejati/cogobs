import pytest

from cogobs.taxonomy.loader import Taxonomy


def test_taxonomy_rejects_missing_language_exemplars():
    raw = {
        "demo": {
            "dims": {},
            "sub": {
                "demo.one": {
                    "def": "Demo",
                    "fa": ["متن"],
                    "en": ["text"],
                }
            },
        }
    }

    with pytest.raises(ValueError, match="non-empty ar exemplars"):
        Taxonomy(raw)


def test_taxonomy_rejects_vector_ids_outside_their_family():
    raw = {
        "demo": {
            "dims": {},
            "sub": {
                "other.one": {
                    "def": "Demo",
                    "fa": ["متن"],
                    "ar": ["نص"],
                    "en": ["text"],
                }
            },
        }
    }

    with pytest.raises(ValueError, match="شناسهٔ ناسازگار"):
        Taxonomy(raw)
