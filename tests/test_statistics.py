import math
from benchmarks.statistics import (
    brier_score,
    cohens_d,
    expected_calibration_error,
    holm_bonferroni,
    paired_bootstrap_p,
    wilcoxon_test,
)


def test_cohens_d_perfect_separation_returns_inf():
    assert math.isinf(cohens_d([100.0, 100.0, 100.0], [0.0, 0.0, 0.0]))
    assert cohens_d([50.0, 50.0], [50.0, 50.0]) == 0.0


def test_paired_bootstrap_p_never_zero():
    p = paired_bootstrap_p([100.0] * 40, [0.0] * 40, n_boot=10000)
    assert p >= 1.0 / 10000.0
    assert paired_bootstrap_p([1.0, 2.0], [1.0, 2.0]) == 1.0


def test_wilcoxon_zero_diff_returns_one():
    assert wilcoxon_test([5.0, 5.0, 5.0], [5.0, 5.0, 5.0]) == 1.0


def test_brier_and_ece():
    confs = [0.9, 0.8, 0.2, 0.1]
    outs = [True, True, False, False]
    assert brier_score(confs, outs) < 0.05
    ece, bins = expected_calibration_error(confs, outs, n_bins=5)
    assert 0.0 <= ece <= 1.0
    assert len(bins) >= 2


def test_holm_bonferroni_monotonic():
    adj = holm_bonferroni({"a": 0.001, "b": 0.04})
    assert adj["a"] == 0.002
    assert adj["b"] == 0.04
