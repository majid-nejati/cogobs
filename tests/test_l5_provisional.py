from cogobs.l5.product import Product


def test_provisional_banner():
    product = Product("p", "profile", ["fa"], "E1", provisional=True)
    assert "بازبینی نشده" in product.as_dict()["banner"]


def test_final_banner():
    product = Product("p", "profile", ["fa"], "E1", provisional=False)
    assert "بازبینی نشده" not in product.as_dict()["banner"]
