"""PlanValidator — the kitchen's quality gate.

Audits a MenuPlanner draft against the diet's constraint rules and, when a
violation is found, feeds the issues back for a corrective re-plan. This is
the first real agent-to-agent feedback loop in the pipeline:
MenuPlanner drafts → PlanValidator audits → (fail) → MenuPlanner redrafts.
If the redraft also fails, the planner's built-in recipe plan is used instead.
"""

import re

from backend.agents.llm import complete_json

MAX_ATTEMPTS = 2

# Plant-based lookalikes that must never count as animal products.
_PLANT_EXCEPTIONS = {
    "coconut milk", "almond milk", "oat milk", "soy milk",
    "almond butter", "peanut butter", "cashew cream", "coconut cream",
    "vegan mayo", "cauliflower rice", "vegan cheese", "coconut yogurt",
    # Exact phrases only: this set applies to every diet, so a "starts with
    # vegan" rule would wrongly let "vegan bread" pass keto.
    "vegan feta", "tofu feta", "vegan bacon", "tempeh bacon", "coconut bacon",
    "mushroom bacon", "vegan paneer", "tofu paneer", "vegan ghee", "vegan butter",
    "vegan yogurt", "vegan cream cheese",
    "bean curd", "oyster mushroom", "oyster mushrooms",
    "cauliflower steak", "cauliflower steaks",
    "vegan parmesan", "vegan mozzarella", "vegan cheddar", "vegan ricotta",
    "tofu ricotta", "cashew ricotta", "cashew cheese",
    "vegan ham", "vegan sausage", "vegan sausages",
    "vegan mayonnaise", "vegan sour cream",
}

# Forbidden items (singular form) and required ingredient groups (alternatives)
# per diet. Matching is token-level, so "ground beef" hits "beef" and
# "greek yogurt" hits "yogurt", while "coconut milk" is exempted above.
DIET_RULES: dict[str, dict] = {
    "vegan": {
        "forbidden": ["chicken", "beef", "pork", "lamb", "turkey", "fish", "salmon",
                      "tuna", "shrimp", "egg", "milk", "cheese", "butter", "yogurt",
                      "cream", "honey", "mayonnaise", "gelatin", "paneer", "ghee",
                      "feta", "bacon",
                      # cheese and dairy
                      "parmesan", "mozzarella", "cheddar", "ricotta", "halloumi",
                      "mascarpone", "brie", "camembert", "gouda", "gruyere",
                      "provolone", "pecorino", "burrata", "buttermilk", "kefir",
                      "curd", "whey", "casein", "mayo", "yoghurt", "gruyère",
                      "parmigiano", "gorgonzola", "manchego", "gelatine", "aioli",
                      "dahi", "raita", "lassi", "khoya", "malai",
                      # meat
                      "ham", "sausage", "salami", "pepperoni", "prosciutto",
                      "chorizo", "pancetta", "duck", "veal", "mutton", "goat",
                      "venison", "rabbit", "steak", "meat", "meatball", "lard",
                      "sirloin", "ribeye", "brisket", "mince", "keema", "bone",
                      # seafood ("anchovie" and "octopu" are "anchovies" and
                      # "octopus" after _singular removes the last "s")
                      "cod", "prawn", "crab", "lobster", "squid", "oyster", "clam",
                      "mussel", "scallop", "anchovy", "anchovie", "sardine",
                      "mackerel", "trout", "tilapia", "halibut", "haddock", "bass",
                      "calamari", "octopu", "seafood", "rohu"],
        "requires": [],
    },
    "keto": {
        "forbidden": ["rice", "pasta", "bread", "potato", "sugar", "oat", "flour",
                      "corn", "banana", "honey", "syrup", "lentil", "bean"],
        "requires": [],
    },
    "high-protein": {
        "forbidden": [],
        "requires": [["chicken", "beef", "turkey", "pork", "fish", "salmon", "tuna",
                      "shrimp", "tofu", "tempeh", "egg", "yogurt", "lentil",
                      "chickpea", "bean", "edamame", "protein"]],
    },
    "mediterranean": {
        "forbidden": [],
        "requires": [["olive", "fish", "salmon", "tuna", "chickpea", "lentil", "bean",
                      "feta", "olive", "quinoa", "ricotta", "tomato", "basil", "yogurt"]],
    },
    "gluten-free": {
        "forbidden": ["wheat", "barley", "rye", "pasta", "bread", "flour",
                      "couscous", "soy", "beer"],
        "requires": [],
    },
    "balanced": {
        "forbidden": [],
        "requires": [["chicken", "beef", "fish", "salmon", "tuna", "shrimp", "tofu",
                      "egg", "yogurt", "lentil", "chickpea", "bean", "turkey", "pork"]],
    },
}


def _singular(word: str) -> str:
    """Simple plural to singular: "tomatoes" -> "tomato", "eggs" -> "egg"."""
    if len(word) <= 3:
        return word
    if word.endswith("oes"):
        return word[:-2]
    return word[:-1] if word.endswith("s") else word


def _tokens(ingredient: str) -> set[str]:
    """Lowercased, singularized word tokens of an ingredient."""
    # Keep only runs of letters, so "ham, diced" and "chicken/beef" still match.
    words = re.findall(r"[^\W\d_]+", ingredient.lower())
    return {_singular(w) for w in words}


def _violations(plan: list[dict], diet: str) -> list[str]:
    rules = DIET_RULES.get(diet.strip().lower(), DIET_RULES["balanced"])
    issues: list[str] = []
    for meal in plan:
        name = meal.get("meal", "?")
        ings = [str(i).strip().lower() for i in meal.get("ingredients", [])]
        tokens = set()
        for ing in ings:
            tokens |= _tokens(ing)
        for forbidden in rules["forbidden"]:
            hit = any(
                ing not in _PLANT_EXCEPTIONS and forbidden in _tokens(ing)
                for ing in ings
            )
            if hit:
                issues.append(f'"{name}" contains {forbidden} — not allowed on a {diet} diet')
                break
        for group in rules["requires"]:
            if not any(alt in tokens for alt in group):
                issues.append(
                    f'"{name}" lacks a key {diet} ingredient '
                    f'(expected one of: {", ".join(group)})'
                )
    return issues


class PlanValidator:
    """Audits meal plans against dietary constraints."""

    def check(self, plan: list[dict], diet: str) -> dict:
        issues = _violations(plan, diet)
        return {"passed": not issues, "issues": issues}

    def _critique(self, plan: list[dict], diet: str, issues: list[str]) -> str | None:
        """One-sentence LLM note on why the draft was rejected (failure path only)."""
        import json

        system = (
            "You are PlanValidator, the quality-gate agent in a multi-agent kitchen. "
            "A meal plan was rejected by the diet rules. Write ONE concise, friendly "
            "sentence explaining the main problem to the user. "
            'Return ONLY a JSON object like {"note": "..."}.'
        )
        user = json.dumps(
            {"diet": diet, "plan": plan, "violations": issues}, ensure_ascii=False
        )
        data = complete_json(system, user)
        note = data.get("note") if isinstance(data, dict) else None
        return note if isinstance(note, str) else None

    def plan_and_validate(
        self, planner, diet: str, days: int
    ) -> tuple[list[dict], dict]:
        """Draft + audit with one corrective re-plan round. Never raises.

        If both drafts fail, the built-in recipe plan is used and checked too.
        info["fallback"] is True when the final plan came from the built-in
        recipes (Groq failed, or both drafts broke the rules).
        info["attempts"] counts planner drafts only.
        """
        plan = planner.plan_meals(diet=diet, days=days)
        result = self.check(plan, diet)
        info: dict = {
            "passed": result["passed"],
            "issues": result["issues"],
            "attempts": 1,
            "critique": None,
            "fallback": planner.used_builtin,
        }
        if result["passed"]:
            return plan, info

        # --- feedback loop: tell the planner what was wrong, redraft ---
        info["critique"] = self._critique(plan, diet, result["issues"])
        plan = planner.plan_meals(diet=diet, days=days, feedback=result["issues"])
        result = self.check(plan, diet)
        info["attempts"] = 2

        # Still wrong: use our own recipes, and check them like any other plan.
        if not result["passed"]:
            plan = planner.builtin_plan(diet=diet, days=days)
            result = self.check(plan, diet)

        # The redraft may have come from Groq or from our recipes, so ask again.
        info["fallback"] = planner.used_builtin
        info["passed"] = result["passed"]
        info["issues"] = result["issues"]
        return plan, info
