from cogobs.l5.profile import build


def trap(v="V4.1", ev="E1", clean=True, langs=("fa",)):
    return {
        "operation_id": "o1",
        "gate_clean": clean,
        "evidence": ev,
        "ready_vectors": [v],
        "langs": list(langs),
    }


def test_includes_high_u():
    assert (
        len(build([trap()], set(), {"V4.1": {"u": 0.9, "n": 20}}, "fa", 0.7))
        == 1
    )


def test_excludes_low_u():
    assert (
        build([trap()], set(), {"V4.1": {"u": 0.4, "n": 20}}, "fa", 0.7) == []
    )


def test_excludes_null_u():
    assert (
        build([trap()], set(), {"V4.1": {"u": None, "n": 3}}, "fa", 0.7) == []
    )


def test_excludes_other_family():
    assert (
        build([trap("V5.1")], set(), {"V5.1": {"u": 0.9, "n": 20}}, "fa", 0.7)
        == []
    )


def test_excludes_hidden():
    assert (
        build([trap()], {"V4.1"}, {"V4.1": {"u": 0.9, "n": 20}}, "fa", 0.7)
        == []
    )


def test_dedupes_vector():
    traps = [trap(), trap()]
    assert (
        len(build(traps, set(), {"V4.1": {"u": 0.9, "n": 20}}, "fa", 0.7)) == 1
    )


def test_text_in_language():
    claim = build(
        [trap(langs=("ar",))],
        set(),
        {"V4.1": {"u": 0.9, "n": 20}},
        "ar",
        0.7,
    )[0]
    assert "المتجه" in claim.text
