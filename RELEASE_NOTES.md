# Release Notes – v0.1.0 (2026-07-31)

## Overview
Initial prototype of the **AI‑Chef Planner** – an autonomous multi‑agent system that:
- Generates weekly meal plans based on dietary constraints.
- Checks pantry inventory and reports missing ingredients.
- Mocks a grocery order placement.
- Provides a CLI (`chef`) and a FastAPI endpoint (`POST /plan`).
- Persists state in PostgreSQL via Docker.
- Includes automated tests, CI/CD pipeline, and documentation.

## Added Components
- `backend/db/models.py` – SQLAlchemy models for `Recipe`, `Ingredient`, and association table.
- `backend/agents/*` – stub agents: `MenuPlannerAgent`, `InventoryChecker`, `ShopperAgent`, `OrchestratorAgent`.
- `backend/cli.py` – click‑based entry point (`chef` command).
- `backend/api/app.py` – FastAPI stub with `/plan` endpoint and OpenAPI spec.
- `tests/` – unit and integration tests for all agents and models.
- `docker-compose.yml` – PostgreSQL service and volume setup.
- `.github/workflows/ci.yml` – GitHub Actions CI pipeline (tests, coverage, Docker build & push).
- `docs/README.md` – quick‑start guide and API usage.
- `RELEASE_NOTES.md` – this document.
- `pyproject.toml` – project metadata, dependencies, and console‑script entry point.

## Backward Compatibility
- This is the **first public release** – no previous versions to migrate from.
- All APIs are stubbed and intended for demonstration / extensibility.

## Known Limitations
- The grocery order placement is a **mock**; real API integration requires authentication and HTTPS.
- Validation and error handling are minimal.
- The FastAPI server runs in **development mode** only; production deployment requires proper WSGI/ASGI server configuration.

## Next Steps (Planned for v0.2.0)
- Implement real grocery‑API integration (Instacart / local store).
- Add user authentication and profile persistence.
- Expand recipe DB with richer data.
- Add comprehensive validation and error handling.
- Provide a React/Vite front‑end UI.

---

**Tag:** `v0.1.0` (planned – not yet tagged)  
**Commit:** `dd704ae` (initial scaffold) → `e806022` (added DB service) → `68f1fbb` (added pantry JSON).
