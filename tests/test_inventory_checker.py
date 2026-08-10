def test_inventory_checker_flags_missing():
    from backend.agents.inventory_checker import InventoryChecker

    checker = InventoryChecker()
    missing = checker.check(ingredients=["flour", "sugar"], pantry=["eggs", "milk"])
    assert "flour" in missing
