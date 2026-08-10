from fastapi.testclient import TestClient

from backend.api.app import app

client = TestClient(app)


def test_plan_endpoint_returns_agent_and_plan():
    resp = client.post("/plan", json={"diet": "vegan", "days": 3})
    assert resp.status_code == 200
    data = resp.json()
    assert data["agent"] == "MenuPlanner"
    assert len(data["plan"]) == 3
    assert all({"day", "meal", "emoji", "ingredients"} <= set(m) for m in data["plan"])


def test_plan_reports_model():
    resp = client.post("/plan", json={"diet": "vegan", "days": 1})
    assert resp.status_code == 200
    assert isinstance(resp.json()["model"], str)
    assert resp.json()["model"]


def test_plan_reports_validation():
    resp = client.post("/plan", json={"diet": "vegan", "days": 1})
    assert resp.status_code == 200
    validation = resp.json()["validation"]
    assert isinstance(validation["passed"], bool)
    assert isinstance(validation["issues"], list)
    assert validation["attempts"] >= 1


def test_plan_runs_full_pipeline():
    resp = client.post("/plan", json={"diet": "keto", "days": 2})
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data["missing"], list)
    assert data["order"]["status"] in {"confirmed", "nothing-needed"}
    assert data["order"]["order_id"] is None or data["order"]["order_id"].startswith("ord-")


def test_plan_rejects_days_out_of_range():
    resp = client.post("/plan", json={"diet": "vegan", "days": 0})
    assert resp.status_code == 422


def test_pantry_endpoint():
    resp = client.get("/pantry")
    assert resp.status_code == 200
    assert isinstance(resp.json(), dict)


def test_pantry_update_restocks(tmp_path):
    from backend.agents.inventory_checker import InventoryChecker

    pantry_file = tmp_path / "pantry.json"
    pantry_file.write_text('{"eggs": 12}')
    checker = InventoryChecker(pantry_path=str(pantry_file))

    updated = checker.update(["eggs", "spinach", "spinach"])
    assert updated == {"eggs": 13, "spinach": 2}
    assert checker.check(["eggs", "spinach"]) == []  # nothing missing anymore
    assert checker.add_item("milk")["milk"] == 1


def test_plan_serves_frontend_index():
    resp = client.get("/")
    assert resp.status_code == 200
    assert "AI" in resp.text
