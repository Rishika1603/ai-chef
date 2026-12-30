import json
import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.agents.inventory_checker import InventoryChecker
from backend.agents.llm import active_model
from backend.agents.menu_planner import MenuPlannerAgent
from backend.agents.orchestrator import OrchestratorAgent
from backend.agents.shopper import ShopperAgent
from backend.agents.validator import PlanValidator
from backend.db import database as db
from backend.db.models import Order, Plan

load_dotenv()  # GROQ_API_KEY, DATABASE_URL, etc.

FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend"
# Serve the built Vite app when present, otherwise fall back to the source dir.
STATIC_DIR = FRONTEND_DIR / "dist" if (FRONTEND_DIR / "dist").exists() else FRONTEND_DIR


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="AI Chef API", version="0.1.0", lifespan=lifespan)

cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://localhost:8000"
    ).split(",")
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class PlanRequest(BaseModel):
    diet: str = Field(..., min_length=1)
    days: int = Field(7, ge=1, le=14)


class PantryItemRequest(BaseModel):
    item: str = Field(..., min_length=1)
    qty: int = Field(1, ge=1, le=99)


def _persist(result: dict, diet: str, days: int) -> None:
    """Best-effort persistence — never breaks the request when the DB is down."""
    if not db.db_available():
        return
    session = db.session()
    if session is None:
        return
    try:
        session.add(
            Plan(
                diet=diet,
                days=days,
                model=result["model"],
                meals=json.dumps(result["plan"], ensure_ascii=False),
            )
        )
        session.add(
            Order(
                order_id=result["order"].get("order_id"),
                status=result["order"]["status"],
                ingredients=json.dumps(result["order"]["ingredients"]),
            )
        )
        session.commit()
    except Exception:  # noqa: BLE001
        session.rollback()
    finally:
        session.close()


@app.get("/health")
async def health():
    """Liveness probe for the host (Render, etc.)."""
    return {"status": "ok"}


@app.post("/plan")
async def plan(request: PlanRequest):
    """Run the full agent pipeline: route -> plan -> check pantry -> shop."""
    orchestrator = OrchestratorAgent()
    # The Groq client is synchronous, so run these calls in a thread.
    # Otherwise they would freeze the server for every other user.
    route = await run_in_threadpool(orchestrator.route, f"{request.diet} meal plan")

    plan, validation = await run_in_threadpool(
        PlanValidator().plan_and_validate,
        MenuPlannerAgent(), request.diet, request.days,
    )
    # Pantry calls stay on the event loop on purpose: pantry.json is read, changed
    # and written back, so parallel threads could lose each other's updates.
    ingredients = sorted({ing for meal in plan for ing in meal["ingredients"]})
    checker = InventoryChecker()
    missing = checker.check(ingredients)
    order = ShopperAgent().place_order(missing)

    # Close the loop: the delivery restocks the pantry (opt-out via env for tests).
    pantry = checker.load()
    if order["status"] == "confirmed" and os.getenv("PANTRY_AUTO_UPDATE", "1") != "0":
        pantry = checker.update(order["ingredients"])

    # Groq did not write a built-in fallback plan, so don't credit it.
    model = None if validation["fallback"] else active_model()

    result = {
        "agent": route["agent_name"],
        "model": model or "rule-based (recipe DB)",
        "plan": plan,
        "validation": validation,
        "missing": missing,
        "order": order,
        "pantry": pantry,
    }
    _persist(result, request.diet, request.days)
    return result


@app.get("/pantry")
async def pantry():
    """Return the current pantry snapshot (loaded from pantry.json)."""
    return InventoryChecker().load()


@app.post("/pantry")
async def add_pantry_item(request: PantryItemRequest):
    """Add or top up a pantry item."""
    return InventoryChecker().add_item(request.item, request.qty)


@app.get("/plans")
async def plans(limit: int = 10):
    """Recent generated meal plans (from PostgreSQL)."""
    if not db.db_available():
        raise HTTPException(status_code=503, detail="Database not configured")
    session = db.session()
    try:
        rows = session.query(Plan).order_by(Plan.id.desc()).limit(limit).all()
        return [
            {
                "id": p.id,
                "diet": p.diet,
                "days": p.days,
                "model": p.model,
                "meals": json.loads(p.meals),
                "created_at": p.created_at.isoformat() if p.created_at else None,
            }
            for p in rows
        ]
    finally:
        session.close()


@app.get("/orders")
async def orders(limit: int = 10):
    """Recent grocery orders (from PostgreSQL)."""
    if not db.db_available():
        raise HTTPException(status_code=503, detail="Database not configured")
    session = db.session()
    try:
        rows = session.query(Order).order_by(Order.id.desc()).limit(limit).all()
        return [
            {
                "id": o.id,
                "order_id": o.order_id,
                "status": o.status,
                "ingredients": json.loads(o.ingredients),
                "created_at": o.created_at.isoformat() if o.created_at else None,
            }
            for o in rows
        ]
    finally:
        session.close()


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
