from collections import Counter
from collections.abc import Hashable, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class BinarySummary:
    total: int
    decided: int
    abstained: int
    true_positive: int
    true_negative: int
    false_positive: int
    false_negative: int
    coverage: float | None
    selective_accuracy: float | None


def binary_summary(
    actual: Sequence[bool],
    predicted: Sequence[bool | None],
) -> BinarySummary:
    if len(actual) != len(predicted):
        raise ValueError("actual and predicted must have the same number of items")
    if any(type(label) is not bool for label in actual):
        raise ValueError("actual labels must be booleans")
    if any(label is not None and type(label) is not bool for label in predicted):
        raise ValueError("predicted labels must be booleans or None")

    tp = sum(gold and guess is True for gold, guess in zip(actual, predicted))
    tn = sum(not gold and guess is False for gold, guess in zip(actual, predicted))
    fp = sum(not gold and guess is True for gold, guess in zip(actual, predicted))
    fn = sum(gold and guess is False for gold, guess in zip(actual, predicted))
    total = len(actual)
    decided = tp + tn + fp + fn
    correct = tp + tn
    return BinarySummary(
        total=total,
        decided=decided,
        abstained=total - decided,
        true_positive=tp,
        true_negative=tn,
        false_positive=fp,
        false_negative=fn,
        coverage=decided / total if total else None,
        selective_accuracy=correct / decided if decided else None,
    )


def nominal_alpha(codings: Sequence[Sequence[Hashable | None]]) -> float | None:
    observed_disagreements = 0
    observed_pairs = 0
    pooled: Counter[Hashable] = Counter()

    for unit in codings:
        labels = [label for label in unit if label is not None]
        pooled.update(labels)
        for left_index, left in enumerate(labels):
            for right in labels[left_index + 1 :]:
                observed_pairs += 1
                observed_disagreements += left != right

    total_labels = sum(pooled.values())
    if observed_pairs == 0 or total_labels < 2:
        return None
    expected_disagreement = 1 - sum(
        count * (count - 1) for count in pooled.values()
    ) / (total_labels * (total_labels - 1))
    if expected_disagreement == 0:
        return None
    observed_disagreement = observed_disagreements / observed_pairs
    return 1 - observed_disagreement / expected_disagreement
