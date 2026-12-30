import pytest

from backend.agents import llm
from backend.agents.orchestrator import OrchestratorAgent


def test_orchestrator_routes_to_menu_planner():
    from backend.agents.orchestrator import OrchestratorAgent

    orchestrator = OrchestratorAgent()
    step = orchestrator.route("plan vegan meals")
    assert step["agent_name"] == "MenuPlanner"


def test_orchestrator_routes_any_diet_to_menu_planner():
    from backend.agents.orchestrator import OrchestratorAgent

    orchestrator = OrchestratorAgent()
    step = orchestrator.route("plan keto meals")
    assert step["agent_name"] == "MenuPlanner"


def test_orchestrator_routes_inventory():
    from backend.agents.orchestrator import OrchestratorAgent

    orchestrator = OrchestratorAgent()
    step = orchestrator.route("check inventory")
    assert step["agent_name"] == "InventoryChecker"


def test_orchestrator_rejects_unknown_intent():
    from backend.agents.orchestrator import OrchestratorAgent
    import pytest

    orchestrator = OrchestratorAgent()
    with pytest.raises(ValueError):
        orchestrator.route("do the laundry")


def _counting_client(calls, content):
    """Fake Groq client that notes every call and answers with content.

    When content is None the call fails.
    """
    def create(**kwargs):
        calls.append(kwargs)
        if content is None:
            raise TimeoutError("Groq is down")
        message = type("Msg", (), {"content": content})()
        return type("Resp", (), {"choices": [type("C", (), {"message": message})()]})()

    completions = type("Completions", (), {"create": staticmethod(create)})()
    chat = type("Chat", (), {"completions": completions})()
    return type("Client", (), {"chat": chat})()


@pytest.mark.parametrize(
    "text, agent",
    [("vegan meal plan", "MenuPlanner"), ("Check Inventory", "InventoryChecker")],
)
def test_orchestrator_clear_text_skips_groq(monkeypatch, text, agent):
    calls = []
    client = _counting_client(calls, None)
    monkeypatch.setattr(llm, "get_client", lambda: client)
    assert OrchestratorAgent().route(text)["agent_name"] == agent
    assert calls == []


@pytest.mark.parametrize(
    "text", ["what's in my pantry?", "plan meals from my inventory"]
)
def test_orchestrator_unclear_text_asks_groq(monkeypatch, text):
    calls = []
    client = _counting_client(calls, '{"intent": "inventory"}')
    monkeypatch.setattr(llm, "get_client", lambda: client)
    assert OrchestratorAgent().route(text)["agent_name"] == "InventoryChecker"
    assert len(calls) == 1


def test_orchestrator_both_words_without_groq_picks_menu_planner(monkeypatch):
    monkeypatch.setattr(llm, "get_client", lambda: None)
    route = OrchestratorAgent().route("plan meals from my inventory")
    assert route["agent_name"] == "MenuPlanner"
