"""Statistical analysis: Paired Bootstrap (10,000 iters), 95% CI, Wilcoxon, Cohen's d, Holm-Bonferroni."""

from __future__ import annotations

import math
from typing import Dict, List, Tuple

import numpy as np
from scipy import stats


def bootstrap_ci_95(values: List[float], n_boot: int = 10000, seed: int = 42) -> Tuple[float, float, float]:
    arr = np.asarray(values, dtype=float)
    if len(arr) == 0:
        return 0.0, 0.0, 0.0
    mean = float(np.mean(arr))
    if np.all(arr == arr[0]):
        return mean, mean, mean
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(arr), size=(n_boot, len(arr)))
    boot_means = np.mean(arr[idx], axis=1)
    lo, hi = np.percentile(boot_means, [2.5, 97.5])
    return mean, float(lo), float(hi)


def paired_bootstrap_p(a: List[float], b: List[float], n_boot: int = 10000, seed: int = 42) -> float:
    diff = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    if len(diff) == 0 or np.all(diff == 0):
        return 1.0
    rng = np.random.default_rng(seed)
    obs = float(np.mean(diff))
    centered = diff - obs
    idx = rng.integers(0, len(diff), size=(n_boot, len(diff)))
    boot = np.mean(centered[idx], axis=1)
    p = float(np.mean(np.abs(boot) >= abs(obs)))
    return p


def wilcoxon_test(a: List[float], b: List[float]) -> float:
    diff = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    if np.all(diff == 0):
        return 1.0
    try:
        _, p = stats.wilcoxon(a, b, zero_method="wilcox", alternative="two-sided")
        return float(p) if not math.isnan(p) else 1.0
    except Exception:
        return 1.0


def cohens_d(a: List[float], b: List[float]) -> float:
    xa = np.asarray(a, dtype=float)
    xb = np.asarray(b, dtype=float)
    if len(xa) < 2 or len(xb) < 2:
        return 0.0
    diff_mean = float(np.mean(xa) - np.mean(xb))
    sa = float(np.std(xa, ddof=1))
    sb = float(np.std(xb, ddof=1))
    pooled = math.sqrt(((len(xa) - 1) * sa ** 2 + (len(xb) - 1) * sb ** 2) / (len(xa) + len(xb) - 2))
    if pooled == 0:
        if diff_mean == 0:
            return 0.0
        return math.copysign(999.0, diff_mean)  # Zero-variance complete separation
    return float(diff_mean / pooled)


def holm_bonferroni(p_values: Dict[str, float]) -> Dict[str, float]:
    items = sorted(p_values.items(), key=lambda kv: kv[1])
    m = len(items)
    adjusted: Dict[str, float] = {}
    prev = 0.0
    for rank, (k, p) in enumerate(items):
        adj = min(1.0, max(prev, p * (m - rank)))
        adjusted[k] = adj
        prev = adj
    return adjusted
