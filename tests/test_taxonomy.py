from pathlib import Path

from cogobs.taxonomy import Taxonomy, Vector, load


ROOT = Path(__file__).resolve().parents[1]


def test_demo_taxonomy_loads_and_has_all_languages():
    taxonomy = load(ROOT / "data" / "vector_taxonomy.json")

    assert len(taxonomy) == 1
    assert isinstance(taxonomy, Taxonomy)
    assert taxonomy.families() == ["demo"]
    vector = taxonomy.get("demo.example")
    assert isinstance(vector, Vector)
    assert set(vector.exemplars) == {"fa", "ar", "en"}
