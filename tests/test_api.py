import asyncio
import threading

import httpx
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


def _fake_result(fallback):
    """A small valid (plan, validation) pair, like plan_and_validate returns."""
    plan = [{"day": 1, "meal": "Tofu Tacos", "emoji": "🌮", "ingredients": ["tofu"]}]
    validation = {"passed": True, "issues": [], "attempts": 2,
                  "critique": None, "fallback": fallback}
    return plan, validation


def test_plan_fallback_is_not_credited_to_llm(monkeypatch):
    monkeypatch.setattr(
        "backend.api.app.PlanValidator.plan_and_validate",
        lambda self, planner, diet, days: _fake_result(fallback=True),
    )
    monkeypatch.setattr("backend.api.app.active_model", lambda: "llama-3.3-70b-versatile")
    resp = client.post("/plan", json={"diet": "vegan", "days": 1})
    assert resp.status_code == 200
    assert resp.json()["model"] == "rule-based (recipe DB)"


def test_health_answers_while_plan_is_running(monkeypatch):
    started, release = threading.Event(), threading.Event()

    def slow_plan(self, planner, diet, days):
        started.set()
        release.wait(timeout=5)  # stands in for a slow Groq call
        return _fake_result(fallback=False)

    monkeypatch.setattr("backend.api.app.PlanValidator.plan_and_validate", slow_plan)

    async def scenario():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as ac:
            task = asyncio.create_task(ac.post("/plan", json={"diet": "vegan", "days": 1}))
            try:
                # Wait without blocking the loop. Stop early if the request ended.
                for _ in range(500):
                    if started.is_set() or task.done():
                        break
                    await asyncio.sleep(0.01)
                assert started.is_set()
                health = await ac.get("/health")
                assert health.status_code == 200
                # If /plan blocked the event loop, it would be finished by now.
                assert not task.done()
            finally:
                release.set()
            assert (await task).status_code == 200

    asyncio.run(scenario())


def test_plan_with_groq_down_uses_recipes(monkeypatch):
    calls = []

    def create(**kwargs):
        calls.append(kwargs["model"])
        raise TimeoutError("Groq is down")

    completions = type("Completions", (), {"create": staticmethod(create)})()
    chat = type("Chat", (), {"completions": completions})()
    fake = type("Client", (), {"chat": chat})()
    monkeypatch.setattr("backend.agents.llm.get_client", lambda: fake)
    monkeypatch.setenv("PANTRY_AUTO_UPDATE", "0")

    resp = client.post("/plan", json={"diet": "vegan", "days": 1})
    assert resp.status_code == 200
    assert resp.json()["model"] == "rule-based (recipe DB)"
    # One draft tried on two models, and no call for routing.
    assert len(calls) == 2
