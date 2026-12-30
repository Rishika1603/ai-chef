"""Tests for the Groq LLM integration (mocked — no network, no key needed)."""

import json

import pytest

from backend.agents import llm
from backend.agents.menu_planner import MenuPlannerAgent
from backend.agents.orchestrator import OrchestratorAgent
from backend.agents.validator import PlanValidator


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


GOOD_MEAL = {"meal": "Tofu Tacos", "ingredients": ["tofu", "lime"]}


@pytest.mark.parametrize(
    "payload",
    [
        {"plan": [dict(GOOD_MEAL, ingredients=None)]},
        {"plan": [dict(GOOD_MEAL, ingredients="tofu, lime")]},
        {"plan": [dict(GOOD_MEAL, ingredients=[])]},
        {"plan": [dict(GOOD_MEAL, ingredients=["tofu", None])]},
        {"plan": [dict(GOOD_MEAL, meal=None)]},
        {"plan": ["Tofu Tacos"]},
        [GOOD_MEAL],
        {"plan": "Tofu Tacos"},
        {"plan": [GOOD_MEAL, dict(GOOD_MEAL, ingredients=None)]},  # one bad of two
    ],
)
def test_menu_planner_bad_answer_uses_builtin_plan(monkeypatch, payload):
    monkeypatch.setattr(llm, "get_client", lambda: _fake_client(json.dumps(payload)))
    planner = MenuPlannerAgent()
    assert planner.plan_meals("vegan", 2) == planner.builtin_plan("vegan", 2)


def test_plan_and_validate_survives_null_ingredients(monkeypatch):
    payload = json.dumps({"plan": [dict(GOOD_MEAL, ingredients=None)]})
    monkeypatch.setattr(llm, "get_client", lambda: _fake_client(payload))
    _, info = PlanValidator().plan_and_validate(MenuPlannerAgent(), "vegan", 1)
    assert info["passed"] is True


def test_menu_planner_keeps_meal_with_null_tags(monkeypatch):
    payload = json.dumps({"plan": [dict(GOOD_MEAL, tags=None)]})
    monkeypatch.setattr(llm, "get_client", lambda: _fake_client(payload))
    plan = MenuPlannerAgent().plan_meals("vegan", 1)
    assert plan[0]["meal"] == "Tofu Tacos"
    assert plan[0]["tags"] == []


def test_orchestrator_list_intent_uses_rules(monkeypatch):
    monkeypatch.setattr(llm, "get_client", lambda: _fake_client('{"intent": ["inventory"]}'))
    # Both keywords, so Groq is asked and its bad answer has to be ignored.
    route = OrchestratorAgent().route("plan meals from my inventory")
    assert route["agent_name"] == "MenuPlanner"


def _recording_client(models: list, content: str | None = None):
    """Fake client that notes each model used. Raises when content is None."""

    class FakeCompletions:
        def create(self, **kwargs):
            models.append(kwargs["model"])
            if content is None:
                raise TimeoutError("too slow")
            return FakeResponse(content)

    chat = type("Chat", (), {"completions": FakeCompletions()})()
    return type("Client", (), {"chat": chat})()


@pytest.mark.parametrize("content", ["[1, 2]", None])
def test_complete_json_tries_fallback_once_then_gives_up(monkeypatch, content):
    models = []
    monkeypatch.setattr(llm, "get_client", lambda: _recording_client(models, content))
    assert llm.complete_json("system", "user") is None
    assert models == [llm.DEFAULT_MODEL, llm.FALLBACK_MODEL]


def test_get_client_sets_time_limit(monkeypatch):
    seen = {}
    monkeypatch.setattr(llm, "OpenAI", lambda **kwargs: seen.update(kwargs))
    monkeypatch.setattr(llm, "_client", None)
    monkeypatch.setenv("GROQ_API_KEY", "dummy")
    llm.get_client()
    assert seen["timeout"] == 20.0
    assert seen["max_retries"] == 0


@pytest.mark.parametrize(
    "bad",
    [
        {"meal": "Tofu \ud83c"},
        {"ingredients": ["tofu", "lime \ud83c"]},
        {"emoji": "\ud83c"},
        {"description": "Crispy tofu \ud83c"},
        {"tags": ["Quick \ud83c"]},
    ],
)
def test_menu_planner_half_emoji_uses_builtin_plan(monkeypatch, bad):
    # json.dumps escapes the lone surrogate, like Groq text can
    payload = json.dumps({"plan": [dict(GOOD_MEAL, **bad)]})
    monkeypatch.setattr(llm, "get_client", lambda: _fake_client(payload))
    planner = MenuPlannerAgent()
    plan = planner.plan_meals("vegan", 1)
    assert plan == planner.builtin_plan("vegan", 1)
    json.dumps(plan, ensure_ascii=False).encode("utf-8")


def test_menu_planner_keeps_real_emoji(monkeypatch):
    payload = json.dumps({"plan": [dict(GOOD_MEAL, emoji="🌮")]})
    monkeypatch.setattr(llm, "get_client", lambda: _fake_client(payload))
    plan = MenuPlannerAgent().plan_meals("vegan", 1)
    assert plan[0]["meal"] == "Tofu Tacos"
    assert plan[0]["emoji"] == "🌮"


def test_menu_planner_too_few_meals_uses_builtin_plan(monkeypatch):
    payload = json.dumps({"plan": [GOOD_MEAL]})
    monkeypatch.setattr(llm, "get_client", lambda: _fake_client(payload))
    planner = MenuPlannerAgent()
    plan = planner.plan_meals("vegan", 3)
    assert len(plan) == 3
    assert plan == planner.builtin_plan("vegan", 3)


def test_menu_planner_cuts_extra_meals(monkeypatch):
    names = ["Tofu Tacos", "Bean Soup", "Lime Rice"]
    payload = json.dumps({"plan": [dict(GOOD_MEAL, meal=n) for n in names]})
    monkeypatch.setattr(llm, "get_client", lambda: _fake_client(payload))
    plan = MenuPlannerAgent().plan_meals("vegan", 2)
    assert [m["meal"] for m in plan] == names[:2]
