from cogobs.l2.index import _fmt


def test_format_is_pgvector_literal():
    assert _fmt([0.5, -0.25]) == "[0.500000,-0.250000]"
