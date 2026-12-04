"""Fit and apply per-family, per-language isotonic calibration curves."""
from __future__ import annotations

import math
from collections.abc import Iterable
from itertools import pairwise

_LANGUAGES = {"fa", "ar", "en"}


class CalibratorRegistry:
    def __init__(self) -> None:
        self._curves: dict[tuple[str, str], tuple[tuple[float, float], ...]] = {}

    def fit(
        self,
        family: str,
        lang: str,
        scores: Iterable[float],
        labels: Iterable[float],
    ) -> None:
        key = self._key(family, lang)
        score_values = [self._probability(value, "score") for value in scores]
        label_values = [self._label(value) for value in labels]
        if not score_values:
            raise ValueError("Calibration data must not be empty")
        if len(score_values) != len(label_values):
            raise ValueError("Calibration scores and labels must have equal lengths")

        grouped: list[list[float]] = []
        for score, label in sorted(zip(score_values, label_values)):
            if grouped and score == grouped[-1][0]:
                grouped[-1][1] += label
                grouped[-1][2] += 1
            else:
                grouped.append([score, label, 1])

        blocks: list[list[float]] = []
        for index, (_, label_sum, count) in enumerate(grouped):
            blocks.append([float(index), float(index), label_sum, count])
            while (
                len(blocks) > 1
                and blocks[-2][2] / blocks[-2][3] > blocks[-1][2] / blocks[-1][3]
            ):
                right = blocks.pop()
                left = blocks.pop()
                blocks.append(
                    [
                        left[0],
                        right[1],
                        left[2] + right[2],
                        left[3] + right[3],
                    ]
                )

        fitted = [0.0] * len(grouped)
        for start, end, label_sum, count in blocks:
            value = label_sum / count
            for position in range(int(start), int(end) + 1):
                fitted[position] = value

        self._curves[key] = tuple(
            (grouped[index][0], fitted[index]) for index in range(len(grouped))
        )

    def apply(self, family: str, lang: str, score: float) -> float:
        key = self._key(family, lang)
        score = self._probability(score, "score")
        points = self._curves.get(key)
        if points is None:
            return score
        if score <= points[0][0]:
            return points[0][1]
        if score >= points[-1][0]:
            return points[-1][1]
        for (left_score, left_value), (right_score, right_value) in pairwise(points):
            if score <= right_score:
                fraction = (score - left_score) / (right_score - left_score)
                return left_value + fraction * (right_value - left_value)
        raise RuntimeError(f"Could not interpolate calibration curve for {key}")

    @staticmethod
    def _key(family: str, lang: str) -> tuple[str, str]:
        if not isinstance(family, str) or not family:
            raise ValueError("Calibration family must be a non-empty string")
        if not isinstance(lang, str) or lang not in _LANGUAGES:
            raise ValueError(f"Unsupported calibration language: {lang}")
        return family, lang

    @staticmethod
    def _probability(value: float, name: str) -> float:
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or not 0 <= value <= 1
        ):
            raise ValueError(f"Calibration {name} must be a finite number in [0, 1]")
        return float(value)

    @staticmethod
    def _label(value: float) -> float:
        if isinstance(value, bool):
            return float(value)
        label = CalibratorRegistry._probability(value, "label")
        if label not in (0.0, 1.0):
            raise ValueError("Calibration labels must be binary (0 or 1)")
        return label
