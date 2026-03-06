from __future__ import annotations

from math import erf, sqrt
from random import Random


def normal_cdf(z: float) -> float:
    return 0.5 * (1 + erf(z / sqrt(2)))


def two_tailed_p_from_z(z: float) -> float:
    return 2 * (1 - normal_cdf(abs(z)))


def proportion_z_test(
    success_a: float,
    total_a: float,
    success_b: float,
    total_b: float,
) -> float:
    if min(total_a, total_b) <= 0:
        return 1.0
    p_a = success_a / total_a
    p_b = success_b / total_b
    pooled = (success_a + success_b) / (total_a + total_b)
    denom = sqrt(max(pooled * (1 - pooled) * ((1 / total_a) + (1 / total_b)), 1e-12))
    z = (p_b - p_a) / denom
    return max(0.0, min(1.0, two_tailed_p_from_z(z)))


def bootstrap_mean_pvalue(
    baseline: list[float], post: list[float], iterations: int = 2000, seed: int = 7
) -> float:
    if not baseline or not post:
        return 1.0
    rng = Random(seed)
    observed = (sum(post) / len(post)) - (sum(baseline) / len(baseline))
    centered = [x - (sum(baseline) / len(baseline)) for x in baseline] + [
        x - (sum(post) / len(post)) for x in post
    ]
    n_a = len(baseline)
    n_b = len(post)
    extreme = 0
    for _ in range(iterations):
        sample_a = [centered[rng.randrange(len(centered))] for _ in range(n_a)]
        sample_b = [centered[rng.randrange(len(centered))] for _ in range(n_b)]
        diff = (sum(sample_b) / n_b) - (sum(sample_a) / n_a)
        if abs(diff) >= abs(observed):
            extreme += 1
    return (extreme + 1) / (iterations + 1)
