from __future__ import annotations

from collections.abc import Mapping
from collections.abc import Set as AbstractSet


def family_eval(
    gold: Mapping[str, AbstractSet[str]], predicted: Mapping[str, AbstractSet[str]]
) -> dict[str, dict[str, float | int]]:
    families = sorted(
        {family for values in gold.values() for family in values}
        | {family for values in predicted.values() for family in values}
    )
    results: dict[str, dict[str, float | int]] = {}
    for family in families:
        actual = {unit for unit, values in gold.items() if family in values}
        guesses = {unit for unit, values in predicted.items() if family in values}
        true_positive = len(actual & guesses)
        precision = true_positive / len(guesses) if guesses else 0.0
        recall = true_positive / len(actual) if actual else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        results[family] = {
            "support": len(actual),
            "predicted": len(guesses),
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
        }
    return results
