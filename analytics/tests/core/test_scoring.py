import numpy as np
import pandas as pd
import pytest

from analytics.core.indicators import COMPONENTS
from analytics.core.scoring import PulseModel


def test_scores_in_range(model):
    s = model.scores
    for c in list(COMPONENTS) + ["pulse_score"]:
        v = s[c].dropna()
        assert ((v >= 0) & (v <= 100)).all(), c


def test_pulse_renormalises_over_available_components():
    frame = pd.DataFrame({c: [80.0] for c in COMPONENTS})
    frame.loc[0, "tourism"] = np.nan
    tpi, cov = PulseModel.pulse(frame, {"employment": .3, "business": .25, "tourism": .2, "night_lights": .15, "web": .1})
    assert tpi.iloc[0] == pytest.approx(80.0)
    assert cov.iloc[0] == pytest.approx(0.8)


def test_reweighting_changes_scores(model):
    before = model.latest()["pulse_score"].to_numpy()
    model.reweight({"employment": 1, "business": 0, "tourism": 0, "night_lights": 0, "web": 0})
    after = model.latest()
    assert not np.allclose(before, after["pulse_score"].to_numpy())
    assert np.allclose(after["pulse_score"], after["employment"])


def test_latest_period_has_full_coverage_thanks_to_carry_forward(model):
    assert (model.latest()["coverage"] > 0.99).all()
    assert model.latest()["stale_unemployment_rate"].all()


def test_negative_weights_rejected():
    with pytest.raises(ValueError):
        PulseModel({"employment": 0, "business": 0, "tourism": 0, "night_lights": 0, "web": 0})


def test_ranking_matches_planted_ground_truth(model):
    latest = model.latest().set_index("territory_name")["pulse_score"]
    assert latest.idxmax() == "Tanger-Assilah"
    assert latest.idxmin() == "Ouezzane"
