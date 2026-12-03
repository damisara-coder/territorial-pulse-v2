import pandas as pd

from analytics.models.nowcasting import run_nowcast


def test_nowcast_beats_naive_and_is_calibrated(nowcast):
    nc = nowcast
    bt = nc["backtest"]
    assert bt["mae_model"] < bt["mae_naive"]
    assert 0.6 <= bt["interval_empirical_coverage"] <= 0.95
    tanger = nc["nowcasts"]["TTA-01"]
    assert len(tanger) == 3 and all(p["low"] <= p["value"] <= p["high"] for p in tanger)
    mc = nc["model_comparison"]
    assert len(mc["mae"]) == 4 and mc["best"] in mc["mae"]


def test_nowcast_without_target():
    assert run_nowcast(pd.DataFrame({"territory_id": [], "date": []}))["available"] is False
