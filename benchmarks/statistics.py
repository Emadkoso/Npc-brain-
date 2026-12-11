"""Statistical analysis: Paired Bootstrap (10,000 iters), 95% CI, Wilcoxon, Cohen's d, Holm-Bonferroni, Brier & ECE."""

from __future__ import annotations

import math
from typing import Dict, List, Sequence, Tuple

import numpy as np
from scipy import stats


def bootstrap_ci_95(values: Sequence[float], n_boot: int = 10000, seed: int = 42) -> Tuple[float, float, float]:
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


def paired_bootstrap_p(a: Sequence[float], b: Sequence[float], n_boot: int = 10000, seed: int = 42) -> float:
    """Two-sided / directional paired bootstrap p-value with strict floor 1 / n_boot."""
    xa = np.asarray(a, dtype=float)
    xb = np.asarray(b, dtype=float)
    if len(xa) == 0 or len(xa) != len(xb):
        return 1.0
    diffs_obs = xa - xb
    if np.all(diffs_obs == 0):
        return 1.0
    rng = np.random.default_rng(seed)
    n = len(xa)
    obs_diff = float(np.mean(diffs_obs))
    idx = rng.integers(0, n, size=(n_boot, n))
    boot_diffs = np.mean(diffs_obs[idx], axis=1)
    if obs_diff >= 0:
        p = float(np.mean(boot_diffs <= 0))
    else:
        p = float(np.mean(boot_diffs >= 0))
    return max(p, 1.0 / float(n_boot))


def wilcoxon_test(a: Sequence[float], b: Sequence[float]) -> float:
    diff = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    if len(diff) == 0 or np.all(diff == 0):
        return 1.0
    try:
        _, p = stats.wilcoxon(a, b, zero_method="zsplit", alternative="two-sided")
        return float(p) if not math.isnan(p) else 1.0
    except Exception:
        return 1.0


def cohens_d(a: Sequence[float], b: Sequence[float]) -> float:
    xa = np.asarray(a, dtype=float)
    xb = np.asarray(b, dtype=float)
    if len(xa) < 2 or len(xb) < 2:
        return 0.0
    diff_mean = float(np.mean(xa) - np.mean(xb))
    va = float(np.var(xa, ddof=1))
    vb = float(np.var(xb, ddof=1))
    if va == 0.0 and vb == 0.0:
        if diff_mean == 0.0:
            return 0.0
        return float("inf") if diff_mean > 0 else float("-inf")
    pooled_std = math.sqrt((va + vb) / 2.0)
    if pooled_std == 0.0:
        return float("inf") if diff_mean > 0 else float("-inf")
    return float(diff_mean / pooled_std)


def brier_score(confidences: Sequence[float], outcomes: Sequence[bool | float]) -> float:
    """Brier score = mean((confidence - outcome)^2).
    Note: Low Brier with constant confidence=1.0 and outcome=True can mask uncalibrated overconfidence;
    always pair with ECE and a reliability curve.
    """
    if len(confidences) == 0:
        return 0.0
    c = np.asarray(confidences, dtype=float)
    y = np.asarray(outcomes, dtype=float)
    return float(np.mean((c - y) ** 2))


def expected_calibration_error(
    confidences: Sequence[float],
    outcomes: Sequence[bool | float],
    n_bins: int = 10,
) -> Tuple[float, List[Tuple[float, float, int]]]:
    """Compute ECE and per-bin (mean_conf, mean_acc, count) across n_bins."""
    if len(confidences) == 0:
        return 0.0, []
    c = np.clip(np.asarray(confidences, dtype=float), 0.0, 1.0)
    y = np.asarray(outcomes, dtype=float)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    bin_stats: List[Tuple[float, float, int]] = []
    n = len(c)
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        if i == n_bins - 1:
            mask = (c >= lo) & (c <= hi)
        else:
            mask = (c >= lo) & (c < hi)
        cnt = int(np.sum(mask))
        if cnt > 0:
            mc = float(np.mean(c[mask]))
            ma = float(np.mean(y[mask]))
            ece += (cnt / n) * abs(mc - ma)
            bin_stats.append((mc, ma, cnt))
    return float(ece), bin_stats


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
