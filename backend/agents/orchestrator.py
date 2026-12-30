# backend/agents/orchestrator.py
from backend.agents.llm import complete_json

_INTENTS = {
    "meal": {"agent_name": "MenuPlanner", "tool": "plan_meals"},
    "inventory": {"agent_name": "InventoryChecker", "tool": "check"},
}


def _llm_route(intent: str) -> dict | None:
    """Classify the intent with Groq. Returns None if Groq gives no usable answer."""
    system = (
        "You are Orchestrator, the routing agent of a multi-agent kitchen. "
        'Classify the user intent into exactly one of: "meal", "inventory". '
        'Return ONLY a JSON object like {"intent": "meal"}.'
    )
    data = complete_json(system, f"User request: {intent}")
    choice = data.get("intent") if isinstance(data, dict) else None
    # Check the type first: a list or dict here would crash the "in" lookup.
    if isinstance(choice, str) and choice in _INTENTS:
        return dict(_INTENTS[choice])
    return None


class OrchestratorAgent:
    """
    Routing layer – maps a user intent string to a specialist agent and the
    tool name that should be invoked. Uses keyword rules first, and asks Groq
    only when the text is unclear.
    """

    def route(self, intent: str) -> dict:
        """Return the agent and tool for this text. Raises ValueError if unknown."""
        text = intent.lower()
        found = [word for word in _INTENTS if word in text]
        # Exactly one keyword is clear enough, so skip the slow Groq call.
        if len(found) == 1:
            return dict(_INTENTS[found[0]])
        llm_route = _llm_route(intent)
        if llm_route is not None:
            return llm_route
        # Groq gave nothing. If both words are there, "meal" wins.
        if found:
            return dict(_INTENTS["meal"])
        raise ValueError("Unknown intent")
