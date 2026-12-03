
from analytics.decision.investment_priority import investment_priority
from analytics.decision.policy_evaluation import evaluate_policy
from analytics.mock.generator import POLICY


def test_policy_evaluation_recovers_planted_effect(model):
    res = evaluate_policy(model, [POLICY["territory_id"]], POLICY["start"])
    assert res["effect"] > 2
    assert res["p_value_permutation"] <= 0.5
    assert "parallel_trends_plausible" in res


def test_investment_priority_ranks_fragile_first(model, panel):
    p = investment_priority(model, panel)
    assert p[0]["territory_id"] == "TTA-08"
    assert [r["priority_rank"] for r in p] == list(range(1, len(p) + 1))
