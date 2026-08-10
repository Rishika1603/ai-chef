def test_menu_planner_stub_returns_schedule():
    from backend.agents.menu_planner import MenuPlannerAgent

    agent = MenuPlannerAgent()
    schedule = agent.plan_meals(diet="vegan", days=7)
    assert len(schedule) == 7
