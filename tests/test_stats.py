from app.analysis.stats import bootstrap_mean_pvalue, proportion_z_test


def test_proportion_z_detects_difference():
    p = proportion_z_test(100, 1000, 70, 1000)
    assert p < 0.05


def test_bootstrap_mean_pvalue_detects_shift():
    baseline = [2.3, 2.4, 2.2, 2.35, 2.3, 2.25, 2.31]
    post = [1.7, 1.68, 1.72, 1.69, 1.71, 1.67, 1.7]
    p = bootstrap_mean_pvalue(baseline, post, iterations=600)
    assert p < 0.05
