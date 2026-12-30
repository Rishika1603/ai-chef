# backend/agents/orchestrator.py
from backend.agents.llm import complete_json

_INTENTS = {
    "meal": {"agent_name": "MenuPlanner", "tool": "plan_meals"},
    "inventory": {"agent_name": "InventoryChecker", "tool": "check"},
}


def _llm_route(intent: str) -> dict | None:
    """Classify the intent with Groq; falls back to None (rule routing)."""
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
    tool name that should be invoked. Uses Groq when a key is configured,
    otherwise keyword rules.
    """

    def route(self, intent: str) -> dict:
        llm_route = _llm_route(intent)
        if llm_route is not None:
            return llm_route
        if "meal" in intent:
            return {"agent_name": "MenuPlanner", "tool": "plan_meals"}
        if "inventory" in intent:
            return {"agent_name": "InventoryChecker", "tool": "check"}
        raise ValueError("Unknown intent")
