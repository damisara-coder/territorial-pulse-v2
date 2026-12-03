import json

import pytest

from analytics.assistant.tools import TOOL_SPECS, EngineToolbox


@pytest.fixture(scope="module")
def tb():
    return EngineToolbox.mock()


def _check_strict(schema):
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == set(schema["properties"])
    for p in schema["properties"].values():
        if p.get("type") == "object":
            _check_strict(p)
        if p.get("type") == "array" and p["items"].get("type") == "object":
            _check_strict(p["items"])


def test_specs_are_strict_compatible():
    assert len({t["name"] for t in TOOL_SPECS}) == len(TOOL_SPECS)
    for t in TOOL_SPECS:
        assert t["description"] and t["name"].isidentifier()
        _check_strict(t["input_schema"])


def test_every_tool_runs_and_is_json(tb):
    calls = {
        "list_territories": {},
        "get_territory_profile": {"territory": "chefchaouen"},
        "compare_territories": {"territory_a": "Tanger", "territory_b": "Ouezzane"},
        "simulate_changes": {"territory": "Al Hoceima", "changes": [{"indicator": "tourist_nights", "change_pct": 10}]},
        "find_best_lever": {"territory": "Ouezzane", "target_gain_points": 5},
        "run_crash_test": {"scenario": "remittance_drop", "custom_shocks": []},
        "optimise_budget": {"budget_mdh": 200, "equity": 1},
        "get_alerts": {},
        "get_methodology": {},
    }
    assert set(calls) == {t["name"] for t in TOOL_SPECS}
    for name, args in calls.items():
        text, err = tb.call_json(name, args)
        assert not err, (name, text)
        out = json.loads(text)
        assert out["donnees_fictives"] is True


def test_custom_crash_test(tb):
    out = tb.call("run_crash_test", {"scenario": "custom", "custom_shocks": [{"channel": "border", "shock_pct": -100}]})
    assert out["territories"][0]["territory_name"] == "M'diq-Fnideq"


def test_errors_are_returned_not_raised(tb):
    text, err = tb.call_json("get_territory_profile", {"territory": "Casablanca"})
    assert err and "Province inconnue" in json.loads(text)["error"]
    text, err = tb.call_json("drop_database", {})
    assert err


def test_profile_contains_explanations(tb):
    p = tb.call("get_territory_profile", {"territory": "Ouezzane"})
    assert p["nowcast"]["explanation"] and p["typology_explanation"]
    assert all(r["rule"] for r in p["recommendations"])
