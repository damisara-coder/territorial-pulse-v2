import pytest

from analytics.decision.simulator import goal_seek, what_if


def test_what_if_is_monotonic(model):
    up = what_if(model, "TTA-07", {"tourist_nights": 0.2})
    down = what_if(model, "TTA-07", {"tourist_nights": -0.2})
    assert down["tpi_after"] <= up["tpi_before"] <= up["tpi_after"]
    assert what_if(model, "TTA-07", {"unemployment_rate": -0.2})["tpi_delta"] > 0


def test_what_if_unknown_indicator(model):
    with pytest.raises(KeyError):
        what_if(model, "TTA-07", {"bitcoin": 1.0})


def test_goal_seek_hits_target(model):
    cur = what_if(model, "TTA-07", {})["tpi_before"]
    gs = goal_seek(model, "TTA-07", "tourist_nights", cur + 2)
    assert gs["reachable"]
    after = what_if(model, "TTA-07", {"tourist_nights": gs["required_change_pct"] / 100})["tpi_after"]
    assert after == pytest.approx(cur + 2, abs=0.2)
    assert not goal_seek(model, "TTA-08", "search_interest", 99)["reachable"]
