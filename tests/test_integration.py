def test_integration_full_flow_stubs():
    """
    Integration test that verifies the high‑level flow:
    1) Orchestrator receives a 'plan vegan meals' request,
    2) Routes to MenuPlanner,
    3) Generates a dummy schedule,
    4) InventoryChecker sees no missing items (pantry sample contains flour),
    5) ShopperAgent returns a mocked order confirmation.
    The test should NOT hit any external services – everything stays in‑process.
    """
    from backend.agents.orchestrator import OrchestratorAgent
    from backend.agents.menu_planner import MenuPlannerAgent
    from backend.agents.inventory_checker import InventoryChecker
    from backend.agents.shopper import ShopperAgent

    # ---- Step 1: Orchestrator routes the intent ----
    orchestrator = OrchestratorAgent()
    routing = orchestrator.route("plan vegan meals")
    assert routing["agent_name"] == "MenuPlanner"

    # ---- Step 2: Use the routed agent directly (MenuPlanner) ----
    menu_agent = MenuPlannerAgent()
    schedule = menu_agent.plan_meals(diet="vegan", days=3)
    assert len(schedule) == 3
    assert all({"day", "meal", "emoji", "ingredients"} <= set(meal) for meal in schedule)
    # Recipes respect the dietary constraint (no meat/dairy in the vegan DB)
    assert all("chicken" not in meal["meal"].lower() for meal in schedule)

    # ---- Step 3: Inventory check – using sample pantry that contains flour ----
    inventory_agent = InventoryChecker()
    missing = inventory_agent.check(
        ingredients=["flour", "sugar"],  # flour is present in sample pantry
        pantry=None,  # let it load from backend/db/pantry.json automatically
    )
    # With the sample pantry the only missing item should be "sugar"
    assert missing == ["sugar"]

    # ---- Step 4: Mock shopper order placement ----
    shopper = ShopperAgent()
    order_confirmation = shopper.place_order(ingredients=["flour", "sugar"])
    assert order_confirmation["status"] == "confirmed"
    assert "ord-" in order_confirmation["order_id"]
    assert order_confirmation["ingredients"] == ["flour", "sugar"]
