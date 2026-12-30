"""
MenuPlannerAgent – builds a daily meal list for a dietary constraint.
Uses Groq's free-tier LLM when GROQ_API_KEY is set, with the built-in
recipe DB as grounding and as the offline fallback.
"""
import json

from backend.agents.llm import complete_json

# A compact built-in recipe DB. Each meal carries ingredients (lowercase,
# matching pantry keys) plus presentation metadata used by the frontend.
RECIPES: dict[str, list[dict]] = {
    "vegan": [
        {"meal": "Creamy Chickpea Coconut Curry", "emoji": "🍛", "description": "Slow-simmered chickpeas in spiced coconut milk with lime and cilantro.", "ingredients": ["chickpeas", "coconut milk", "onion", "garlic", "curry powder", "lime"], "tags": ["High-protein", "One-pot"]},
        {"meal": "Rainbow Buddha Bowl", "emoji": "🥗", "description": "Roasted sweet potato, quinoa and avocado under a tahini drizzle.", "ingredients": ["sweet potato", "quinoa", "avocado", "kale", "tahini", "lemon"], "tags": ["Fiber-rich", "Meal-prep"]},
        {"meal": "Mushroom Stroganoff", "emoji": "🍄", "description": "Creamy cashew sauce over sautéed mushrooms and ribbons of pasta.", "ingredients": ["mushrooms", "cashews", "pasta", "onion", "smoked paprika", "vegetable stock"], "tags": ["Comfort food", "30 min"]},
        {"meal": "Black Bean Tacos", "emoji": "🌮", "description": "Smoky black beans piled into warm tortillas with mango salsa.", "ingredients": ["black beans", "tortillas", "mango", "red onion", "cumin", "cilantro"], "tags": ["Quick", "Family favorite"]},
        {"meal": "Thai Peanut Noodle Bowl", "emoji": "🍜", "description": "Rice noodles tossed in a fiery peanut-lime sauce with crisp veggies.", "ingredients": ["rice noodles", "peanut butter", "soy sauce", "bell pepper", "carrot", "lime"], "tags": ["30 min", "Spicy"]},
        {"meal": "Lentil Shepherd's Pie", "emoji": "🥧", "description": "Herby lentils under a cloud of garlic mashed potato.", "ingredients": ["lentils", "potatoes", "carrot", "celery", "tomato paste", "thyme"], "tags": ["Batch cook", "High-fiber"]},
        {"meal": "Berry Chia Overnight Oats", "emoji": "🫐", "description": "Creamy oat-chia base layered with berries and almond butter.", "ingredients": ["oats", "chia seeds", "almond milk", "blueberries", "almond butter", "maple syrup"], "tags": ["No-cook", "Breakfast"]},
    ],
    "keto": [
        {"meal": "Garlic Butter Steak Bites", "emoji": "🥩", "description": "Seared sirloin bites in garlic-thyme butter with asparagus.", "ingredients": ["sirloin", "butter", "garlic", "asparagus", "thyme", "salt"], "tags": ["High-protein", "20 min"]},
        {"meal": "Cauliflower Mac & Cheese", "emoji": "🧀", "description": "Velvety cheddar sauce over roasted cauliflower.", "ingredients": ["cauliflower", "cheddar", "cream", "parmesan", "mustard", "salt"], "tags": ["Comfort food", "Low-carb"]},
        {"meal": "Avocado Chicken Salad", "emoji": "🥑", "description": "Shredded chicken, avocado and herbs in lemony mayo.", "ingredients": ["chicken breast", "avocado", "mayonnaise", "celery", "lemon", "chives"], "tags": ["No-cook", "Meal-prep"]},
        {"meal": "Zucchini Noodle Carbonara", "emoji": "🍝", "description": "Pancetta and egg sauce over spiralized zucchini.", "ingredients": ["zucchini", "pancetta", "eggs", "parmesan", "black pepper", "parsley"], "tags": ["20 min", "Italian"]},
        {"meal": "Salmon with Dill Butter", "emoji": "🐟", "description": "Crispy-skinned salmon with lemon-dill butter and greens.", "ingredients": ["salmon", "butter", "dill", "lemon", "spinach", "garlic"], "tags": ["Omega-3", "25 min"]},
        {"meal": "Stuffed Bell Peppers", "emoji": "🌶️", "description": "Beef, cheese and riced cauliflower stuffed into roasted peppers.", "ingredients": ["bell peppers", "ground beef", "cauliflower rice", "mozzarella", "onion", "paprika"], "tags": ["Batch cook", "Keto-friendly"]},
        {"meal": "Keto Berry Chia Pudding", "emoji": "🍓", "description": "Coconut chia pudding topped with macerated strawberries.", "ingredients": ["chia seeds", "coconut milk", "strawberries", "vanilla", "sweetener", "lemon zest"], "tags": ["No-cook", "Breakfast"]},
    ],
    "high-protein": [
        {"meal": "Grilled Chicken Burrito Bowl", "emoji": "🍗", "description": "Charred chicken over cilantro-lime rice with black beans and corn salsa.", "ingredients": ["chicken breast", "rice", "black beans", "corn", "lime", "avocado"], "tags": ["40g protein", "Meal-prep"]},
        {"meal": "Tuna Poke-Style Bowl", "emoji": "🐟", "description": "Sushi-grade tuna with edamame, cucumber and sesame rice.", "ingredients": ["tuna", "edamame", "cucumber", "rice", "sesame oil", "soy sauce"], "tags": ["35g protein", "No-cook"]},
        {"meal": "Turkey Chili", "emoji": "🍲", "description": "Three-bean turkey chili with smoky chipotle.", "ingredients": ["ground turkey", "kidney beans", "tomatoes", "onion", "chipotle", "cumin"], "tags": ["High-fiber", "Batch cook"]},
        {"meal": "Egg White Veggie Scramble", "emoji": "🍳", "description": "Fluffy egg whites with peppers, spinach and feta.", "ingredients": ["egg whites", "spinach", "bell pepper", "feta", "olive oil", "oregano"], "tags": ["25g protein", "10 min"]},
        {"meal": "Beef & Broccoli Stir-Fry", "emoji": "🥦", "description": "Velveted beef strips in ginger-garlic soy over broccoli.", "ingredients": ["beef strips", "broccoli", "soy sauce", "ginger", "garlic", "cornstarch"], "tags": ["35g protein", "20 min"]},
        {"meal": "Greek Yogurt Power Parfait", "emoji": "🫙", "description": "High-protein yogurt layered with granola, nuts and honey.", "ingredients": ["greek yogurt", "granola", "walnuts", "honey", "banana", "cinnamon"], "tags": ["No-cook", "Breakfast"]},
        {"meal": "Pork Tenderloin Medallions", "emoji": "🐖", "description": "Rosemary-seared pork medallions with apple slaw.", "ingredients": ["pork tenderloin", "apples", "cabbage", "rosemary", "dijon", "olive oil"], "tags": ["30g protein", "30 min"]},
    ],
    "mediterranean": [
        {"meal": "Greek Lemon Chicken", "emoji": "🍋", "description": "Oregano-lemon chicken with olives, tomatoes and feta.", "ingredients": ["chicken thighs", "lemon", "oregano", "kalamata olives", "tomatoes", "feta"], "tags": ["Mediterranean", "Sheet pan"]},
        {"meal": "Mediterranean Quinoa Salad", "emoji": "🥗", "description": "Quinoa with cucumber, cherry tomatoes, chickpeas and herb vinaigrette.", "ingredients": ["quinoa", "cucumber", "cherry tomatoes", "chickpeas", "parsley", "olive oil"], "tags": ["No-cook", "Vegan option"]},
        {"meal": "Baked Cod with Tomatoes", "emoji": "🐟", "description": "White fish baked in a garlicky tomato-olive sauce.", "ingredients": ["cod", "tomatoes", "garlic", "olives", "capers", "basil"], "tags": ["Omega-3", "30 min"]},
        {"meal": "Roasted Veggie Pasta", "emoji": "🍝", "description": "Whole-wheat penne with balsamic-roasted vegetables and ricotta.", "ingredients": ["penne", "zucchini", "bell pepper", "red onion", "ricotta", "balsamic vinegar"], "tags": ["Vegetarian", "35 min"]},
        {"meal": "Lamb Kofta Wraps", "emoji": "🥙", "description": "Herbed lamb kofta in warm pita with tzatziki and greens.", "ingredients": ["ground lamb", "pita", "cucumber", "greek yogurt", "mint", "garlic"], "tags": ["High-protein", "30 min"]},
        {"meal": "Shakshuka", "emoji": "🍅", "description": "Eggs poached in spiced tomato-pepper sauce with crusty bread.", "ingredients": ["eggs", "tomatoes", "bell pepper", "onion", "cumin", "paprika"], "tags": ["Breakfast", "One-pan"]},
        {"meal": "Feta Watermelon Salad", "emoji": "🍉", "description": "Chilled watermelon, feta and mint with a lime drizzle.", "ingredients": ["watermelon", "feta", "mint", "lime", "red onion", "olive oil"], "tags": ["No-cook", "Refreshing"]},
    ],
    "gluten-free": [
        {"meal": "Coconut Lime Chicken", "emoji": "🥥", "description": "Pan-seared chicken in coconut-lime sauce with jasmine rice.", "ingredients": ["chicken breast", "coconut milk", "lime", "jasmine rice", "ginger", "cilantro"], "tags": ["Dairy-free", "30 min"]},
        {"meal": "Sweet Potato & Black Bean Chili", "emoji": "🍠", "description": "Hearty vegan chili over roasted sweet potato.", "ingredients": ["sweet potato", "black beans", "tomatoes", "onion", "chili powder", "corn"], "tags": ["Vegan", "High-fiber"]},
        {"meal": "Salmon Rice Bowl", "emoji": "🍚", "description": "Teriyaki-glazed salmon over sticky rice with pickled cucumber.", "ingredients": ["salmon", "rice", "cucumber", "rice vinegar", "tamari", "sesame seeds"], "tags": ["25 min", "Meal-prep"]},
        {"meal": "Flourless Chocolate Cake", "emoji": "🍫", "description": "Fudgy almond-chocolate cake with raspberries.", "ingredients": ["dark chocolate", "almonds", "eggs", "sugar", "butter", "raspberries"], "tags": ["Dessert", "Gluten-free"]},
        {"meal": "Caprese Chicken Skillet", "emoji": "🍅", "description": "Chicken simmered with tomatoes, mozzarella and basil.", "ingredients": ["chicken breast", "tomatoes", "mozzarella", "basil", "balsamic vinegar", "garlic"], "tags": ["Low-carb", "One-pan"]},
        {"meal": "Pad Thai (GF)", "emoji": "🍜", "description": "Rice noodles with shrimp, egg and tamarind-lime sauce.", "ingredients": ["rice noodles", "shrimp", "eggs", "tamarind", "fish sauce", "peanuts"], "tags": ["30 min", "Takeout-style"]},
        {"meal": "Banana Oat Pancakes", "emoji": "🥞", "description": "Fluffy oat-blended pancakes with warm berries.", "ingredients": ["oats", "bananas", "eggs", "almond milk", "baking powder", "berries"], "tags": ["Breakfast", "20 min"]},
    ],
    "balanced": [
        {"meal": "Lemon Herb Chicken & Rice", "emoji": "🍗", "description": "Juicy chicken thighs with herb rice and charred lemon.", "ingredients": ["chicken thighs", "rice", "lemon", "parsley", "garlic", "olive oil"], "tags": ["30 min", "Family favorite"]},
        {"meal": "Veggie-Packed Stir-Fry", "emoji": "🥢", "description": "Crisp vegetables and tofu in a sesame-ginger sauce.", "ingredients": ["tofu", "broccoli", "carrot", "bell pepper", "soy sauce", "ginger"], "tags": ["Vegan option", "25 min"]},
        {"meal": "Classic Spaghetti Bolognese", "emoji": "🍝", "description": "Slow-simmered beef ragù over al dente spaghetti.", "ingredients": ["ground beef", "spaghetti", "tomatoes", "onion", "carrot", "parmesan"], "tags": ["Comfort food", "Batch cook"]},
        {"meal": "Salmon & Asparagus Sheet Pan", "emoji": "🐟", "description": "Oven-roasted salmon with asparagus and lemon-dill butter.", "ingredients": ["salmon", "asparagus", "lemon", "dill", "butter", "potatoes"], "tags": ["Omega-3", "30 min"]},
        {"meal": "Huevos Rancheros", "emoji": "🌮", "description": "Fried eggs over corn tortillas with black beans and salsa.", "ingredients": ["eggs", "tortillas", "black beans", "salsa", "avocado", "cilantro"], "tags": ["Breakfast", "20 min"]},
        {"meal": "Chickpea & Spinach Curry", "emoji": "🍛", "description": "Coconut-spiced chickpeas with wilted spinach and rice.", "ingredients": ["chickpeas", "spinach", "coconut milk", "onion", "garlic", "turmeric"], "tags": ["Vegan", "High-fiber"]},
        {"meal": "Greek Yogurt Berry Bowl", "emoji": "🫐", "description": "Creamy yogurt with berries, granola and honey drizzle.", "ingredients": ["greek yogurt", "blueberries", "granola", "honey", "chia seeds", "mint"], "tags": ["No-cook", "Breakfast"]},
    ],
}


def _clean_meal(item, day: int) -> dict | None:
    """Tidy one meal from Groq. None means it is too broken to use."""
    if not isinstance(item, dict):
        return None
    name = item.get("meal")
    if not isinstance(name, str) or not name.strip():
        return None
    ingredients = item.get("ingredients")
    if not isinstance(ingredients, list) or not ingredients:
        return None
    if not all(isinstance(x, str) and x.strip() for x in ingredients):
        return None
    # The fields below are only for display, so a bad value gets a default.
    emoji = item.get("emoji")
    description = item.get("description")
    tags = item.get("tags")
    return {
        "day": day,
        "meal": name.strip(),
        "emoji": emoji if isinstance(emoji, str) else "🍽️",
        "description": description.strip() if isinstance(description, str) else "",
        "ingredients": [x.strip().lower() for x in ingredients][:8],
        "tags": [str(x).strip() for x in tags][:3] if isinstance(tags, list) else [],
    }


def _llm_plan(diet: str, days: int, feedback: list[str] | None = None) -> list[dict] | None:
    """Ask Groq to draft the week, grounded in the recipe DB. None on failure."""
    meals = RECIPES.get(diet.strip().lower(), RECIPES["balanced"])
    reference = json.dumps(meals[:5], ensure_ascii=False)
    system = (
        "You are MenuPlanner, a specialist agent in a multi-agent kitchen. "
        "You build weekly meal plans that respect a user's dietary constraints. "
        "Return ONLY a JSON object with a key \"plan\" holding an array of meals. "
        "Each meal is a JSON object with exactly these keys: "
        "\"meal\" (string, appetizing name), \"emoji\" (single food emoji), "
        "\"description\" (one short sentence), \"ingredients\" (array of lowercase "
        "ingredient names, 4-6 items), \"tags\" (array of 2 short tags). "
        "Keep ingredient names plain and lowercase (e.g. \"olive oil\", not \"Olive Oil\")."
    )
    user = (
        f"Dietary constraint: {diet}. Number of days: {days}.\n"
        "Reference recipes from our DB (adapt or improve them, but stay consistent "
        f"with the constraint):\n{reference}\n"
        "Vary the meals across days — no repeats."
    )
    if feedback:
        user += (
            "\n\nYour previous draft was rejected by the PlanValidator. "
            "Fix these issues in the new draft:\n- " + "\n- ".join(feedback)
        )
    data = complete_json(system, user)
    if not data or not isinstance(data.get("plan"), list):
        return None
    plan = []
    for i, item in enumerate(data["plan"][:days]):
        meal = _clean_meal(item, i + 1)
        if meal is None:
            return None  # one bad meal: drop the whole draft, use our recipes
        plan.append(meal)
    if len(plan) != days:
        return None  # too few meals
    return plan


class MenuPlannerAgent:
    """Selects a week of meals for a given diet — via Groq when a key is set,
    otherwise from the built-in recipe DB.

    used_builtin is True when the last plan came from the recipe DB."""

    def __init__(self):
        self.used_builtin = False

    def plan_meals(self, diet: str, days: int = 7, feedback: list[str] | None = None) -> list[dict]:
        llm_plan = _llm_plan(diet, days, feedback)
        if llm_plan is not None:
            self.used_builtin = False
            return llm_plan
        return self.builtin_plan(diet, days)

    def builtin_plan(self, diet: str, days: int = 7) -> list[dict]:
        """Pick meals from the built-in recipe DB (no LLM call)."""
        self.used_builtin = True
        meals = RECIPES.get(diet.strip().lower(), RECIPES["balanced"])
        return [dict(meals[i % len(meals)], day=i + 1) for i in range(days)]
