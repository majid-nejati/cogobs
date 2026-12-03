from collections.abc import Mapping


def decision_cost(
    prediction: bool | None,
    actual: bool,
    costs: Mapping[str, float],
) -> float:
    if type(actual) is not bool or (prediction is not None and type(prediction) is not bool):
        raise ValueError("prediction and actual must be booleans; prediction may be None")
    if prediction is None:
        key = "c_queue"
    elif prediction and not actual:
        key = "c_fp"
    elif not prediction and actual:
        key = "c_fn"
    else:
        return 0.0
    value = costs.get(key)
    if not isinstance(value, (int, float)) or value < 0:
        raise ValueError(f"costs.{key} must be a non-negative number")
    return float(value)
