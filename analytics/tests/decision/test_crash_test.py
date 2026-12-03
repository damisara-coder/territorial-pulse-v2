from analytics.decision.crash_test import (
    EXPOSURE,
    SCENARIOS,
    indicator_changes,
    run_scenario,
    stress_test,
)


def test_zero_shock_changes_nothing(nmodel):
    rows = run_scenario(nmodel, {})
    assert all(r["delta"] == 0 for r in rows)


def test_unexposed_province_is_not_hit():
    assert indicator_changes("Ouezzane", {"border": -1.0}) == {}
    assert indicator_changes("Inconnue", {"eu_demand": -1.0}) == {}


def test_negative_shock_never_raises_tpi(nmodel):
    for key, sc in SCENARIOS.items():
        rows = run_scenario(nmodel, sc["shocks"])
        if sc.get("positive"):
            assert all(r["delta"] >= 0 for r in rows), key
        else:
            assert all(r["delta"] <= 0 for r in rows), key


def test_most_hit_matches_dominant_exposure(nmodel):
    border = run_scenario(nmodel, SCENARIOS["border_closure"]["shocks"])
    assert border[0]["territory_name"] == "M'diq-Fnideq"
    euro = run_scenario(nmodel, {"eu_demand": -0.3})
    assert euro[0]["territory_name"] in ("Fahs-Anjra", "Tanger-Assilah")
    mre = run_scenario(nmodel, SCENARIOS["remittance_drop"]["shocks"])
    assert mre[0]["territory_name"] == "Al Hoceïma"


def test_changes_are_bounded():
    ch = indicator_changes("M'diq-Fnideq", {"border": -50.0})
    assert all(v >= -0.9 for v in ch.values())


def test_stress_test_summary(nmodel):
    st = stress_test(nmodel)
    assert set(st["territories"]) == set(nmodel.latest()["territory_id"])
    res = [v["resilience"] for v in st["territories"].values()]
    assert min(res) == 0 and max(res) == 100
    assert set(EXPOSURE) >= {v["territory_name"] for v in st["territories"].values()}
