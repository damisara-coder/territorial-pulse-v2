import pandas as pd


def test_yearly_dataset_from_person1_format():
    from analytics.core.loader import prepare_panel
    from analytics.core.scoring import PulseModel
    df = pd.DataFrame({
        "region": ["R"] * 4, "province": ["A", "B", "A", "B"], "province_id": ["A", "B", "A", "B"],
        "year": [2023, 2023, 2024, 2024], "unemployment_rate": [12.4, 10.8, 12.0, 11.0],
        "establishments_created": [100, 50, 120, 40],
    })
    panel, warnings = prepare_panel(df)
    m = PulseModel().fit(panel)
    assert m.latest()["pulse_score"].notna().all()
    assert any("annuelles" in w for w in warnings)
