import pytest

from analytics.models.weighting import WEIGHT_METHODS, weight_sensitivity


def test_weights_sum_to_one(model):
    for name, fn in WEIGHT_METHODS.items():
        w = fn(model)
        assert abs(sum(w.values()) - 1) < 1e-9 or name == "expert"


def test_sensitivity_outputs_valid_intervals(model):
    sens = weight_sensitivity(model, n_draws=300)
    n = model.latest().shape[0]
    for v in sens["per_territory"].values():
        assert 1 <= v["rank_p05"] <= v["rank_median"] <= v["rank_p95"] <= n
        assert 0 <= v["prob_top3"] <= 1
    assert sens["methods"]["expert"]["spearman_vs_current"] == pytest.approx(1.0)
