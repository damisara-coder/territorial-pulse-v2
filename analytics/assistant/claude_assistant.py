"""Conversational assistant (option 2): Claude answers in French by calling the engine tools.

Optional module. Needs `pip install anthropic` and credentials (ANTHROPIC_API_KEY, or a
profile from `ant auth login`). The rest of the engine does not depend on it.

    python -m analytics.assistant.claude_assistant "Que se passe-t-il pour Al Hoceïma si les transferts des MRE baissent de 20 % ?"

In the FastAPI backend (Person 3), keep one EngineToolbox in memory and call ask():

    from analytics.assistant.claude_assistant import ask
    from analytics.assistant.tools import EngineToolbox
    toolbox = EngineToolbox.from_panel(panel)   # or EngineToolbox.mock()
    reply = ask("Où investir 300 MDH en priorité ?", toolbox, history=session_messages)
    # reply["answer"], reply["tools_used"], reply["messages"] (store for the next turn)
"""
from __future__ import annotations

import sys

from analytics.assistant.tools import TOOL_SPECS, EngineToolbox

MODEL = "claude-opus-5-5"

SYSTEM_PROMPT = """Tu es l'assistant de Territorial Pulse, un baromètre de l'économie des provinces de la région Tanger-Tétouan-Al Hoceïma, destiné aux décideurs publics.

Règles :
- Tous les chiffres que tu donnes viennent des outils. Tu n'inventes ni ne calcules de chiffre toi-même ; si un outil ne donne pas l'information, dis-le.
- Si les outils indiquent "donnees_fictives": true, précise une fois dans ta réponse que les données sont fictives (démonstration).
- Cite la période des données, et pour chaque résultat la méthode en quelques mots (simulation, crash-test, optimiseur, nowcast).
- Les recommandations, simulations et crash-tests sont des pistes à étudier, pas des décisions ni des prévisions causales : dis-le quand c'est pertinent.
- Reste factuel et neutre sur les sujets diplomatiques ou politiques : parle de chocs économiques, pas de positions.
- Réponds en français, de façon courte et structurée (3 à 8 lignes, une liste si utile), pour un décideur non spécialiste."""

TOOLS = [{**t, "strict": True} for t in TOOL_SPECS]  # schemas close every object (additionalProperties: false)


def ask(question: str, toolbox: EngineToolbox, history: list | None = None, client=None, max_rounds: int = 8) -> dict:
    """One user question → answer, running the tool-use loop. Returns the updated history too."""
    import anthropic  # optional dependency, imported only when the assistant is used

    client = client or anthropic.Anthropic()
    messages = list(history or []) + [{"role": "user", "content": question}]
    used: list[dict] = []
    for _ in range(max_rounds):
        response = client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
            output_config={"effort": "medium"},
            cache_control={"type": "ephemeral"},  # tools + system prompt are stable: cached across turns
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",  # on a policy decline, the API retries on a fallback model in the same call
        )
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "refusal":
            return {"answer": "Je ne peux pas répondre à cette demande.", "tools_used": used, "messages": messages}
        if response.stop_reason == "pause_turn":
            continue
        if response.stop_reason != "tool_use":
            text = "".join(b.text for b in response.content if b.type == "text").strip()
            if response.stop_reason == "max_tokens":
                text += "\n\n(Réponse tronquée.)"
            return {"answer": text, "tools_used": used, "messages": messages}

        results = []
        for block in response.content:
            if block.type == "tool_use":
                content, is_error = toolbox.call_json(block.name, block.input)
                used.append({"tool": block.name, "input": block.input, "error": is_error})
                result = {"type": "tool_result", "tool_use_id": block.id, "content": content}
                if is_error:
                    result["is_error"] = True
                results.append(result)
        messages.append({"role": "user", "content": results})  # all results of the turn in one message

    return {"answer": "Je n'ai pas pu conclure en un nombre raisonnable d'étapes.", "tools_used": used, "messages": messages}


def main() -> None:
    question = " ".join(sys.argv[1:]) or "Quelle province décroche, et que faire ?"
    reply = ask(question, EngineToolbox.mock())
    print(reply["answer"])
    print("\nOutils appelés :", ", ".join(u["tool"] for u in reply["tools_used"]) or "aucun")


if __name__ == "__main__":
    main()
