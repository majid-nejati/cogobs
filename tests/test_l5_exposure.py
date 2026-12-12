from cogobs.l5.exposure import covers, upgrade

D = {"op1": {"reach": 5}, "op2": {"reach": 0}}


def test_covers_positive():
    assert covers("op1", D)


def test_covers_zero():
    assert not covers("op2", D)


def test_covers_missing():
    assert not covers("opX", D)


def test_upgrade_only_from_e1():
    assert upgrade("E1", "op1", D) == "E2"


def test_upgrade_no_exposure():
    assert upgrade("E1", "op2", D) == "E1"


def test_upgrade_e0_unchanged():
    assert upgrade("E0", "op1", D) == "E0"
