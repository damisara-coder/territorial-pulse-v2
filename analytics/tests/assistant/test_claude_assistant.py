"""The tool-use loop, tested offline with a fake client (no API call, no key)."""
from types import SimpleNamespace as NS

import pytest

from analytics.assistant.claude_assistant import ask
from analytics.assistant.tools import EngineToolbox


class FakeMessages:
    def __init__(self, script):
        self.script, self.calls = list(script), []

    def create(self, **kw):
        self.calls.append(kw)
        return self.script.pop(0)


def _client(script):
    msgs = FakeMessages(script)
    return NS(beta=NS(messages=msgs)), msgs


@pytest.fixture(scope="module")
def tb():
    return EngineToolbox.mock()


def test_loop_runs_tools_then_answers(tb):
    tool_turn = NS(stop_reason="tool_use", content=[
        NS(type="text", text="Je regarde."),
        NS(type="tool_use", id="t1", name="get_territory_profile", input={"territory": "Ouezzane"}),
        NS(type="tool_use", id="t2", name="get_territory_profile", input={"territory": "Atlantis"}),
    ])
    final = NS(stop_reason="end_turn", content=[NS(type="text", text="Ouezzane : TPI 20/100 (données fictives).")])
    client, msgs = _client([tool_turn, final])
    out = ask("Comment va Ouezzane ?", tb, client=client)
    assert out["answer"].startswith("Ouezzane")
    assert [u["tool"] for u in out["tools_used"]] == ["get_territory_profile"] * 2
    results = out["messages"][2]["content"]  # one user message holding both results
    assert {r["tool_use_id"] for r in results} == {"t1", "t2"}
    assert results[1].get("is_error") is True and "is_error" not in results[0]
    kw = msgs.calls[0]
    assert kw["model"] == "claude-opus-5-5" and all(t["strict"] for t in kw["tools"])
    assert kw["fallbacks"] == "default"


def test_refusal_is_handled(tb):
    client, _ = _client([NS(stop_reason="refusal", content=[])])
    assert "ne peux pas" in ask("?", tb, client=client)["answer"]
