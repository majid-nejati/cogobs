"""Load and apply family-language isotonic probability calibration curves."""
from __future__ import annotations

import json
import math
from collections.abc import Mapping, Sequence
from itertools import pairwise
from pathlib import Path
from typing import Any


class IsotonicCalibrator:
    def __init__(self, curves: Mapping[str, Sequence[Sequence[float]]]):
        if not isinstance(curves, Mapping) or not curves:
            raise ValueError("Calibration curves must be a non-empty mapping")
        self._curves: dict[str, tuple[tuple[float, float], ...]] = {}
        for key, raw_points in curves.items():
            if not isinstance(key, str):
                raise TypeError("Calibration curve keys must be strings")
            family, separator, lang = key.partition("|")
            if not separator or not family or lang not in {"fa", "ar", "en"}:
                raise ValueError(f"Invalid calibration curve key: {key}")
            if not isinstance(raw_points, Sequence) or isinstance(raw_points, str):
                raise TypeError(f"Calibration curve {key} must contain score pairs")
            if not raw_points:
                raise ValueError(f"Calibration curve {key} must not be empty")

            points = tuple(self._parse_point(point, key) for point in raw_points)
            for previous, current in pairwise(points):
                if current[0] <= previous[0]:
                    raise ValueError(f"Scores in calibration curve {key} must increase")
                if current[1] < previous[1]:
                    raise ValueError(
                        f"Probabilities in calibration curve {key} must be monotone"
                    )
            self._curves[key] = points

    @staticmethod
    def _parse_point(point: Any, key: str) -> tuple[float, float]:
        if not isinstance(point, Sequence) or isinstance(point, str) or len(point) != 2:
            raise ValueError(f"Calibration curve {key} needs [score, probability] pairs")
        score, probability = point
        values = (score, probability)
        if any(
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or not 0 <= value <= 1
            for value in values
        ):
            raise ValueError(
                f"Calibration curve {key} values must be finite numbers in [0, 1]"
            )
        return float(score), float(probability)

    @classmethod
    def from_file(cls, path: str | Path) -> IsotonicCalibrator:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise TypeError("Calibration artifact must contain an object")
        if type(raw.get("version")) is not int or raw["version"] != 1:
            raise ValueError("Unsupported calibration artifact version")
        curves = raw.get("curves")
        if not isinstance(curves, dict):
            raise TypeError("Calibration artifact must define a curves object")
        return cls(curves)

    def apply(self, family: str, lang: str, score: float) -> float:
        if (
            isinstance(score, bool)
            or not isinstance(score, (int, float))
            or not math.isfinite(score)
            or not 0 <= score <= 1
        ):
            raise ValueError("Calibration score must be a finite number in [0, 1]")
        key = f"{family}|{lang}"
        try:
            points = self._curves[key]
        except KeyError as error:
            raise ValueError(f"No calibration curve for {key}") from error

        if score <= points[0][0]:
            return points[0][1]
        if score >= points[-1][0]:
            return points[-1][1]
        for (left_score, left_probability), (right_score, right_probability) in pairwise(
            points
        ):
            if score <= right_score:
                fraction = (score - left_score) / (right_score - left_score)
                return left_probability + fraction * (right_probability - left_probability)
        raise RuntimeError(f"Could not interpolate calibration curve {key}")

    def fitted(self) -> int:
        return len(self._curves)
