import json

from analytics.mock.generator import POLICY
from analytics.pipeline.run import run


def test_full_run_respects_contract_and_is_json_serialisable(panel):
    from analytics.pipeline.run import _json_default
    res = run(panel, policy=POLICY)
    t = res["territories"][0]
    for key in ("territory_id", "pulse_score", "scores", "trend", "recommendations"):
        assert key in t
    assert set(t["trend"]) >= {"direction", "variation"}
    assert res["meta"]["is_synthetic"] is True
    json.dumps(res, default=_json_default, allow_nan=False)
