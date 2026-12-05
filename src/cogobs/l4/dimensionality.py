"""نگهبان هم‌خطی: همبستگی زوجی و بُعد مؤثر روی ماتریس ۳×۳."""
from __future__ import annotations

import math

MIN_EFFECTIVE_DIM = 1.6


def _corr(a: list[float], b: list[float]) -> float:
    if len(a) != len(b):
        raise ValueError("Correlation series must have equal lengths")
    n = len(a)
    if n < 2:
        return 0.0
    mean_a, mean_b = sum(a) / n, sum(b) / n
    variance_a = sum((value - mean_a) ** 2 for value in a)
    variance_b = sum((value - mean_b) ** 2 for value in b)
    if variance_a == 0 or variance_b == 0:
        return 0.0
    covariance = sum(
        (value_a - mean_a) * (value_b - mean_b)
        for value_a, value_b in zip(a, b)
    )
    return covariance / math.sqrt(variance_a * variance_b)


def _jacobi3(matrix: list[list[float]]) -> list[float]:
    values = [row[:] for row in matrix]
    for _ in range(50):
        p, q = max(
            ((0, 1), (0, 2), (1, 2)),
            key=lambda pair: abs(values[pair[0]][pair[1]]),
        )
        if abs(values[p][q]) < 1e-9:
            break
        theta = 0.5 * math.atan2(
            2 * values[p][q],
            values[q][q] - values[p][p],
        )
        cosine, sine = math.cos(theta), math.sin(theta)
        for k in range(3):
            value_p, value_q = values[k][p], values[k][q]
            values[k][p] = cosine * value_p - sine * value_q
            values[k][q] = sine * value_p + cosine * value_q
        for k in range(3):
            value_p, value_q = values[p][k], values[q][k]
            values[p][k] = cosine * value_p - sine * value_q
            values[q][k] = sine * value_p + cosine * value_q
    return [values[index][index] for index in range(3)]


def report(grad: list[float], lock: list[float], adv: list[float]) -> dict:
    columns = [grad, lock, adv]
    correlations = [
        round(_corr(columns[i], columns[j]), 3)
        for i in range(3)
        for j in range(i + 1, 3)
    ]
    matrix = [
        [1.0, correlations[0], correlations[1]],
        [correlations[0], 1.0, correlations[2]],
        [correlations[1], correlations[2], 1.0],
    ]
    eigenvalues = [max(0.0, value) for value in _jacobi3(matrix)]
    total = sum(eigenvalues) or 1.0
    effective_dim = round(total**2 / sum(value * value for value in eigenvalues), 3)
    return {
        "pairwise_r": correlations,
        "max_abs_r": max(abs(value) for value in correlations),
        "effective_dim": effective_dim,
        "eigenvalues": [round(value, 3) for value in eigenvalues],
        "ok": effective_dim >= MIN_EFFECTIVE_DIM,
    }
