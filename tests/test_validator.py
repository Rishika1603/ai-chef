"""Tests for the PlanValidator and the draft -> audit -> redraft loop."""

import json

import pytest

from backend.agents import llm
from backend.agents.menu_planner import RECIPES, MenuPlannerAgent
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


@pytest.mark.parametrize("item", ["paneer", "ghee", "feta", "bacon"])
def test_rules_reject_more_non_vegan_items(item):
    plan = [{"day": 1, "meal": "Test Meal", "ingredients": [item]}]
    assert any(item in i for i in _violations(plan, "vegan"))


def test_rules_handle_oes_plurals():
    tomatoes = [{"day": 1, "meal": "Tomato Salad", "ingredients": ["tomatoes"]}]
    assert _violations(tomatoes, "mediterranean") == []
    potatoes = [{"day": 1, "meal": "Mash", "ingredients": ["potatoes"]}]
    assert any("potato" in i for i in _violations(potatoes, "keto"))


@pytest.mark.parametrize("diet", list(RECIPES))
def test_builtin_recipes_pass_their_own_rules(diet):
    assert _violations(RECIPES[diet], diet) == []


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
    assert info["fallback"] is False
    assert "chicken" not in json.dumps(plan).lower()


def test_feedback_loop_falls_back_to_builtin_plan(monkeypatch):
    bad = json.dumps({"plan": [dict(CHICKEN_MEAL, day=1)]})
    client = _QueuedClient(bad, '{"note": "nope"}', bad)
    monkeypatch.setattr(llm, "get_client", lambda: client)
    plan, info = PlanValidator().plan_and_validate(MenuPlannerAgent(), "vegan", 1)
    assert info["attempts"] == MAX_ATTEMPTS
    assert info["fallback"] is True
    assert info["passed"] is True
    assert info["issues"] == []
    assert plan == MenuPlannerAgent().builtin_plan("vegan", 1)


def test_failing_builtin_plan_is_reported(monkeypatch):
    class _BadPlanner:
        used_builtin = False

        def plan_meals(self, diet, days, feedback=None):
            return [dict(CHICKEN_MEAL, day=1)]

        def builtin_plan(self, diet, days):
            self.used_builtin = True
            return [dict(CHICKEN_MEAL, day=1)]

    monkeypatch.setattr(llm, "get_client", lambda: None)
    _, info = PlanValidator().plan_and_validate(_BadPlanner(), "vegan", 1)
    assert info["attempts"] == MAX_ATTEMPTS
    assert info["fallback"] is True
    assert info["passed"] is False
    assert info["issues"]


def test_fallback_db_plan_passes_without_llm(monkeypatch):
    monkeypatch.setattr(llm, "get_client", lambda: None)
    plan, info = PlanValidator().plan_and_validate(MenuPlannerAgent(), "vegan", 3)
    assert info["passed"] is True
    assert info["attempts"] == 1
    assert len(plan) == 3


@pytest.mark.parametrize(
    "item",
    ["vegan feta", "tofu feta", "vegan bacon", "tempeh bacon", "coconut bacon",
     "mushroom bacon", "vegan paneer", "tofu paneer", "vegan ghee", "vegan butter",
     "vegan yogurt", "vegan cream cheese"],
)
def test_rules_allow_vegan_substitutes(item):
    plan = [{"day": 1, "meal": "Test Meal", "ingredients": [item]}]
    assert _violations(plan, "vegan") == []


def test_rules_still_reject_vegan_bread_on_keto():
    plan = [{"day": 1, "meal": "Toast", "ingredients": ["vegan bread"]}]
    assert any("bread" in i for i in _violations(plan, "keto"))


@pytest.mark.parametrize("note", [None, 5, ["a"], {"a": "b"}])
def test_critique_ignores_non_string_note(monkeypatch, note):
    monkeypatch.setattr("backend.agents.validator.complete_json", lambda *args: {"note": note})
    assert PlanValidator()._critique([], "vegan", []) is None


def test_critique_with_half_emoji_is_dropped(monkeypatch):
    client = _QueuedClient(*[json.dumps({"note": "Contains chicken \ud83c"})] * 2)
    monkeypatch.setattr(llm, "get_client", lambda: client)
    assert PlanValidator()._critique([CHICKEN_MEAL], "vegan", ["contains chicken"]) is None


@pytest.mark.parametrize(
    "item, word",
    [(w, w) for w in [
        "parmesan", "mozzarella", "cheddar", "ricotta", "halloumi", "mascarpone",
        "brie", "camembert", "gouda", "gruyere", "provolone", "pecorino", "burrata",
        "buttermilk", "kefir", "curd", "whey", "casein", "mayo",
        "ham", "salami", "pepperoni", "prosciutto", "chorizo", "pancetta", "veal",
        "mutton", "venison", "rabbit", "steak", "meat", "lard",
        "crab", "lobster", "squid", "anchovy", "mackerel", "trout", "tilapia", "halibut",
    ]]
    + [("sausages", "sausage"), ("duck breast", "duck"), ("goat", "goat"),
       ("meatballs", "meatball"), ("cod fillet", "cod"), ("prawns", "prawn"),
       ("oysters", "oyster"), ("clams", "clam"), ("mussels", "mussel"),
       ("scallops", "scallop"), ("anchovies", "anchovie"), ("sardines", "sardine")],
)
def test_rules_reject_cheese_meat_and_seafood_on_vegan(item, word):
    plan = [{"day": 1, "meal": "Test Meal", "ingredients": [item]}]
    assert any(f"contains {word} " in i for i in _violations(plan, "vegan"))


@pytest.mark.parametrize(
    "item",
    ["bean curd", "oyster mushroom", "oyster mushrooms", "cauliflower steak",
     "cauliflower steaks", "vegan parmesan", "vegan mozzarella", "vegan cheddar",
     "vegan ricotta", "tofu ricotta", "cashew ricotta", "cashew cheese", "vegan ham",
     "vegan sausage", "vegan sausages", "vegan mayonnaise", "vegan sour cream"],
)
def test_rules_allow_more_plant_based_names(item):
    plan = [{"day": 1, "meal": "Test Meal", "ingredients": [item]}]
    assert _violations(plan, "vegan") == []


def _plan_json(ingredients):
    meal = {"meal": "Test Meal", "ingredients": ingredients}
    return json.dumps({"plan": [meal]})


class _FailingClient(_QueuedClient):
    """Like _QueuedClient, but a queued None means that Groq call fails."""

    @property
    def chat(self):
        def create(**kwargs):
            content = self._queue.pop(0) if self._queue else None
            if content is None:
                raise TimeoutError("Groq is down")
            message = type("M", (), {"content": content})()
            choice = type("C", (), {"message": message})()
            return type("Resp", (), {"choices": [choice]})()

        completions = type("Completions", (), {"create": staticmethod(create)})()
        return type("Chat", (), {"completions": completions})()


def test_fallback_is_true_when_groq_fails_every_call(monkeypatch):
    client = _FailingClient()
    monkeypatch.setattr(llm, "get_client", lambda: client)
    _, info = PlanValidator().plan_and_validate(MenuPlannerAgent(), "vegan", 1)
    assert info["fallback"] is True
    assert info["passed"] is True
    assert info["attempts"] == 1


def test_fallback_is_true_when_groq_fails_on_redraft(monkeypatch):
    # Bad first draft, then the critique and the redraft calls all fail.
    client = _FailingClient(_plan_json(["chicken breast"]))
    monkeypatch.setattr(llm, "get_client", lambda: client)
    _, info = PlanValidator().plan_and_validate(MenuPlannerAgent(), "vegan", 1)
    assert info["fallback"] is True
    assert info["passed"] is True
    assert info["attempts"] == 2


def test_fallback_is_false_for_good_groq_plan(monkeypatch):
    client = _FailingClient(_plan_json(["tofu", "lime"]))
    monkeypatch.setattr(llm, "get_client", lambda: client)
    _, info = PlanValidator().plan_and_validate(MenuPlannerAgent(), "vegan", 1)
    assert info["fallback"] is False
    assert info["passed"] is True
    assert info["attempts"] == 1


@pytest.mark.parametrize(
    "item",
    ["ham, diced", "mozzarella, shredded", "chicken/beef", "cheddar.", "eggs (beaten)",
     "gruyère", "octopus", "keema", "dahi", "sirloin", "2 eggs"],
)
def test_punctuation_does_not_hide_non_vegan_items(item):
    plan = [{"day": 1, "meal": "Test Meal", "ingredients": [item]}]
    assert _violations(plan, "vegan")


@pytest.mark.parametrize("item", ["eggplant", "minced garlic", "tofu, cubed", "hamburger bun"])
def test_similar_looking_vegan_items_are_allowed(item):
    plan = [{"day": 1, "meal": "Test Meal", "ingredients": [item]}]
    assert _violations(plan, "vegan") == []
