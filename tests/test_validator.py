"""Tests for the PlanValidator and the draft -> audit -> redraft loop."""

import json

from backend.agents import llm
from backend.agents.menu_planner import MenuPlannerAgent
from backend.agents.validator import MAX_ATTEMPTS, PlanValidator, _violations


class _QueuedClient:
    """Fake Groq client returning scripted responses, one per call."""

    def __init__(self, *contents):
        self._queue = list(contents)

    @property
    def chat(self):
        class _Chat:
            def __init__(self, queue):
                self._queue = queue

            @property
            def completions(self):
                class _Completions:
                    def __init__(self, queue):
                        self._queue = queue

                    def create(self, **kwargs):
                        content = self._queue.pop(0)
                        return type("Resp", (), {"choices": [type("C", (), {"message": type("M", (), {"content": content})()})()]})()
                return _Completions(self._queue)
        return _Chat(self._queue)


CHICKEN_MEAL = {
    "meal": "Chicken Caesar Salad",
    "emoji": "🥗",
    "description": "Crisp romaine with grilled chicken.",
    "ingredients": ["chicken breast", "romaine", "parmesan"],
    "tags": ["20 min"],
}


def test_rules_catch_forbidden_ingredient():
    plan = [dict(CHICKEN_MEAL, day=1)]
    issues = _violations(plan, "vegan")
    assert any("chicken" in i for i in issues)


def test_rules_allow_plant_based_lookalikes():
    plan = [{"day": 1, "meal": "Coconut Curry", "ingredients": ["chickpeas", "coconut milk", "almond butter"]}]
    assert _violations(plan, "vegan") == []


def test_rules_require_key_ingredient():
    plan = [{"day": 1, "meal": "Plain Salad", "ingredients": ["lettuce", "cucumber"]}]
    assert _violations(plan, "mediterranean")
    assert _violations(plan, "high-protein")


def test_validator_passes_clean_plan():
    plan = [{"day": 1, "meal": "Tofu Tacos", "ingredients": ["tofu", "tortillas", "lime", "cilantro"]}]
    result = PlanValidator().check(plan, "vegan")
    assert result["passed"] is True


def test_feedback_loop_redrafts_until_clean(monkeypatch):
    fixed = json.dumps({"plan": [dict(CHICKEN_MEAL, day=1)]})
    clean = json.dumps({"plan": [{"day": 1, "meal": "Tofu Tacos", "emoji": "🌮",
                                  "description": "Crispy tofu.",
                                  "ingredients": ["tofu", "tortillas", "lime", "cilantro"],
                                  "tags": ["30 min"]}]})
    client = _QueuedClient(fixed, '{"note": "contains chicken"}', clean)
    monkeypatch.setattr(llm, "get_client", lambda: client)
    plan, info = PlanValidator().plan_and_validate(MenuPlannerAgent(), "vegan", 1)
    assert info["attempts"] == 2
    assert info["passed"] is True
    assert info["critique"] == "contains chicken"
    assert "chicken" not in json.dumps(plan).lower()


def test_feedback_loop_reports_failure_without_infinite_loop(monkeypatch):
    bad = json.dumps({"plan": [dict(CHICKEN_MEAL, day=1)]})
    client = _QueuedClient(bad, '{"note": "nope"}', bad)
    monkeypatch.setattr(llm, "get_client", lambda: client)
    plan, info = PlanValidator().plan_and_validate(MenuPlannerAgent(), "vegan", 1)
    assert info["attempts"] == MAX_ATTEMPTS
    assert info["passed"] is False
    assert info["issues"]


def test_fallback_db_plan_passes_without_llm(monkeypatch):
    monkeypatch.setattr(llm, "get_client", lambda: None)
    plan, info = PlanValidator().plan_and_validate(MenuPlannerAgent(), "vegan", 3)
    assert info["passed"] is True
    assert info["attempts"] == 1
    assert len(plan) == 3
