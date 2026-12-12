from cogobs.l5.process import OVERRIDE, weights


def test_override_beats_family_default():
    assert weights("V4.1") == {5: 1.0}
    assert weights("V12.5") == OVERRIDE["V12.5"]


def test_family_default_for_plain_vector():
    assert weights("V5.1") == {1: 0.6, 6: 0.4}


def test_unknown_family_falls_back_to_evidence_weighting():
    assert weights("V99.1") == {3: 1.0}
