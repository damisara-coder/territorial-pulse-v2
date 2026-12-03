
from analytics.analysis import alerts
from analytics.mock.generator import DECROCHAGE


def test_alerts_flag_planted_decrochage(model):
    found = [a for a in alerts.current_alerts(model) if a["territory_id"] == DECROCHAGE["territory_id"]]
    assert any(a["type"] in ("decrochage", "declin_structurel", "multi_degradation") for a in found)


def test_alert_backtest_catches_2020_shock(model):
    bt = alerts.backtest_alerts(model)
    assert bt["peak_month"].startswith("2020-0")
