"""Tests for the Groq LLM integration (mocked — no network, no key needed)."""

from backend.agents import llm
from backend.agents.menu_planner import MenuPlannerAgent
from backend.agents.orchestrator import OrchestratorAgent


class FakeChoice:
    def __init__(self, content: str):
        self.message = type("Msg", (), {"content": content})()


class FakeResponse:
    def __init__(self, content: str):
        self.choices = [FakeChoice(content)]


def _fake_client(content: str):
    class FakeCompletions:
        def create(self, **kwargs):
            return FakeResponse(content)

    class FakeChat:
        completions = FakeCompletions()

    class FakeClient:
        chat = FakeChat()

    return FakeClient()


def test_menu_planner_uses_llm_when_available(monkeypatch):
    payload = (
        '{"plan": [{"meal": "Smoky Tofu Tacos", "emoji": "🌮", '
        '"description": "Crispy tofu with lime crema.", '
        '"ingredients": ["tofu", "tortillas", "lime", "cilantro"], '
        '"tags": ["30 min", "Vegan"]}]}'
    )
    monkeypatch.setattr(llm, "get_client", lambda: _fake_client(payload))
    plan = MenuPlannerAgent().plan_meals(diet="vegan", days=1)
    assert len(plan) == 1
    assert plan[0]["meal"] == "Smoky Tofu Tacos"
    assert plan[0]["day"] == 1
    assert plan[0]["ingredients"] == ["tofu", "tortillas", "lime", "cilantro"]


def test_menu_planner_falls_back_without_key(monkeypatch):
    monkeypatch.setattr(llm, "get_client", lambda: None)
    plan = MenuPlannerAgent().plan_meals(diet="vegan", days=3)
    assert len(plan) == 3
    assert all("day" in m and "ingredients" in m for m in plan)


def test_orchestrator_uses_llm_when_available(monkeypatch):
    monkeypatch.setattr(llm, "get_client", lambda: _fake_client('{"intent": "inventory"}'))
    route = OrchestratorAgent().route("what's in my pantry?")
    assert route["agent_name"] == "InventoryChecker"


def test_orchestrator_falls_back_to_rules(monkeypatch):
    monkeypatch.setattr(llm, "get_client", lambda: None)
    assert OrchestratorAgent().route("plan vegan meals")["agent_name"] == "MenuPlanner"
