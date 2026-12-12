from cogobs.l5.product import Claim, Product, evaluate


def claim(ev="E1", blocked=None):
    return Claim("c1", "t", "a", ["V5.1"], ["o1"], ev, True, blocked)


def prod(claims):
    return Product("p", "map", ["fa"], "E1", claims=claims)


def test_blocked_without_claims():
    assert evaluate(prod([])).status == "blocked"


def test_partial_on_e0():
    product = evaluate(prod([claim("E0")]))
    assert product.status == "partial" and "E1" in product.stopped_at


def test_partial_on_blocked_by():
    assert evaluate(prod([claim("E1", "دلیل")])).status == "partial"


def test_published_when_all_e1():
    assert evaluate(prod([claim(), claim()])).status == "published"


def test_influence_requires_e2():
    product = Product(
        "p",
        "influence",
        ["fa"],
        "E2",
        claims=[claim("E1")],
        provisional=False,
    )
    assert evaluate(product).status == "partial"
    product.claims = [claim("E2")]
    assert evaluate(product).status == "published"


def test_banner_present():
    assert "فرضیهٔ تحلیلی" in prod([]).as_dict()["banner"]


def test_provisional_banner_appended_by_default():
    banner = prod([]).as_dict()["banner"]
    assert "U(P|V)" in banner
    assert banner.startswith("فرضیهٔ تحلیلی")


def test_provisional_banner_omitted_when_cleared():
    product = Product("p", "map", ["fa"], "E1", provisional=False)
    assert "U(P|V)" not in product.as_dict()["banner"]
