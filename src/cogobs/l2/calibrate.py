"""Isotonic calibration per family and language. Version 2."""
from __future__ import annotations

import json
import math
from itertools import pairwise
from pathlib import Path

MIN_FIT_N = 20
_LANGUAGES = {"fa", "ar", "en"}


class Isotonic:
    def __init__(self, xs, ys):
        x_values = [_probability(x, "p_raw") for x in xs]
        y_values = [_probability(y, "p_cal") for y in ys]
        if len(x_values) != len(y_values):
            raise ValueError("Calibration scores and labels must have equal lengths")
        if len(x_values) < MIN_FIT_N:
            raise ValueError(f"Fewer than {MIN_FIT_N} calibration points")
        self.pts = _pava([(x, y, 1) for x, y in zip(x_values, y_values)])
        _check(self.pts)

    def predict(self, x: float) -> float:
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
            raise ValueError("p_raw must be a finite number")
        x = float(x)
        points = self.pts
        if x <= points[0][0]:
            return points[0][1]
        if x >= points[-1][0]:
            return points[-1][1]
        for (x0, y0), (x1, y1) in pairwise(points):
            if x0 <= x <= x1:
                if x1 == x0:
                    return y1
                return y0 + (x - x0) / (x1 - x0) * (y1 - y0)
        return points[-1][1]

    def to_points(self) -> list[list[float]]:
        return [[round(x, 4), round(y, 4)] for x, y in self.pts]

    @classmethod
    def from_points(cls, points) -> Isotonic:
        instance = cls.__new__(cls)
        if not isinstance(points, list):
            raise TypeError("Calibration points must be a list")
        instance.pts = [
            (_probability(point[0], "p_raw"), _probability(point[1], "p_cal"))
            for point in points
            if isinstance(point, (list, tuple)) and len(point) == 2
        ]
        if len(instance.pts) != len(points):
            raise ValueError("Each calibration point must be a [p_raw, p_cal] pair")
        _check(instance.pts)
        return instance


def _probability(value, name: str) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or not 0.0 <= value <= 1.0
    ):
        raise ValueError(f"{name} must be a finite number in [0, 1]")
    return float(value)


def _check(points) -> None:
    if not points:
        raise ValueError("Calibration table is empty")
    for x, y in points:
        _probability(x, "p_raw")
        _probability(y, "p_cal")
    for (x0, y0), (x1, y1) in pairwise(points):
        if x1 < x0:
            raise ValueError("p_raw must be non-decreasing")
        if y1 < y0 - 1e-9:
            raise ValueError("p_cal must be non-decreasing")


def _pava(samples) -> list[tuple[float, float]]:
    grouped: list[list[float]] = []
    for x, y, weight in sorted(samples):
        if grouped and x == grouped[-1][0]:
            grouped[-1][1] += y * weight
            grouped[-1][2] += weight
        else:
            grouped.append([x, y * weight, weight])

    blocks: list[list[float]] = []
    for index, (_, label_sum, weight) in enumerate(grouped):
        blocks.append([float(index), float(index), label_sum, weight])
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
    for start, end, label_sum, weight in blocks:
        value = label_sum / weight
        for index in range(int(start), int(end) + 1):
            fitted[index] = value
    return [(grouped[index][0], fitted[index]) for index in range(len(grouped))]


class CalibratorRegistry:
    def __init__(self):
        self._f: dict[tuple[str, str], Isotonic] = {}
        self.skipped: dict[str, int] = {}

    def fit(self, family: str, lang: str, xs, ys) -> bool:
        key = _key(family, lang)
        x_values = [_probability(x, "p_raw") for x in xs]
        y_values = [_probability(y, "p_cal") for y in ys]
        if len(x_values) != len(y_values):
            raise ValueError("Calibration scores and labels must have equal lengths")
        if len(x_values) < MIN_FIT_N:
            self.skipped[f"{family}|{lang}"] = len(x_values)
            return False
        self._f[key] = Isotonic(x_values, y_values)
        self.skipped.pop(f"{family}|{lang}", None)
        return True

    def apply(self, family: str, lang: str, probability: float) -> float:
        key = _key(family, lang)
        probability = _probability(probability, "p_raw")
        calibrator = self._f.get(key)
        return (
            round(calibrator.predict(probability), 3)
            if calibrator
            else round(probability, 3)
        )

    def fitted(self) -> list[tuple[str, str]]:
        return sorted(self._f)

    def save(self, path: str | Path) -> None:
        payload = {
            f"{family}|{lang}": calibrator.to_points()
            for (family, lang), calibrator in sorted(self._f.items())
        }
        with Path(path).open("w", encoding="utf-8") as destination:
            json.dump(payload, destination, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, path: str | Path) -> CalibratorRegistry:
        with Path(path).open(encoding="utf-8") as source:
            raw = json.load(source)
        if not isinstance(raw, dict):
            raise TypeError("Calibration registry must contain an object")
        if "version" in raw:
            if type(raw.get("version")) is not int or raw["version"] != 1:
                raise ValueError("Unsupported calibration artifact version")
            if not isinstance(raw.get("curves"), dict):
                raise ValueError("Unsupported calibration artifact version")
            raw = raw["curves"]

        registry = cls()
        for key, points in raw.items():
            if not isinstance(key, str) or key.count("|") != 1:
                raise ValueError(f"Invalid calibration key: {key}")
            family, lang = key.split("|")
            registry._f[_key(family, lang)] = Isotonic.from_points(points)
        return registry


def _key(family: str, lang: str) -> tuple[str, str]:
    if not isinstance(family, str) or not family:
        raise ValueError("Calibration family must be a non-empty string")
    if not isinstance(lang, str) or lang not in _LANGUAGES:
        raise ValueError(f"Unsupported calibration language: {lang}")
    return family, lang
