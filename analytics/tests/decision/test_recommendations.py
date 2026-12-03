
from analytics.decision.recommendations import recommend


def test_recommendation_rules_fire_with_evidence():
    recs = recommend({"employment": 20.0, "business": 25.0, "pulse_score": 30.0})
    assert recs[0]["priority"] == "high"
    assert recs[0]["evidence"] == {"employment": 20.0, "business": 25.0}
    assert recommend({"employment": 80.0, "business": 80.0, "pulse_score": 50.0}) == []


def test_recommendations_tolerate_missing_values():
    assert isinstance(recommend({"employment": None}), list)
