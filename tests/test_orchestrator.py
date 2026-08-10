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
