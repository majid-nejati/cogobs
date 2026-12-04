from cogobs.coding.key import score


def test_fail_below_threshold():
    key = {f"i{index}": {"V5.1"} for index in range(10)}

    assert (
        score({"c": {item: {"V5.6"} for item in key}}, key)["c"]["passed"]
        is False
    )


def test_pass_on_match():
    key = {f"i{index}": {"V5.1"} for index in range(10)}

    assert (
        score({"c": {item: {"V5.1"} for item in key}}, key)["c"]["passed"]
        is True
    )
