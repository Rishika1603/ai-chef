# AI-Chef Planner

Autonomous multi-agent meal planning system. See [docs/README.md](docs/README.md) for the quick-start guide.

## Frontend

A Vite + React + TypeScript + Tailwind single-page app with a glassmorphism
design, animated aurora background, and a live agent-pipeline visualization.

```bash
cd frontend
npm install
npm run dev        # dev server on :5173 (proxies /plan & /pantry to :8000)
npm run build      # production build -> frontend/dist (served by FastAPI)
```

The FastAPI app serves the built app automatically: `frontend/dist` is mounted
at `/` when present. Rebuild after backend changes are picked up.

Extra: `http://localhost:8000/?demo` renders the finished planner state
instantly (used for screenshots/demos, no API call).

## Docker (PostgreSQL + app)

The project ships a multi-stage `Dockerfile` and a `docker-compose.yml` with a
Postgres service. No root required — on this machine it runs via **Podman**
(rootless, Docker-compatible):

```bash
# one-time: user-level Docker Compose plugin (no root)
mkdir -p ~/.docker/cli-plugins
curl -sL -o ~/.docker/cli-plugins/docker-compose \
  https://github.com/docker/compose/releases/latest/download/docker-compose-linux-x86_64
chmod +x ~/.docker/cli-plugins/docker-compose

# one-time: start the Docker-compatible API socket (rootless)
mkdir -p /run/user/$(id -u)/podman
podman system service --time=0 unix:///run/user/$(id -u)/podman/podman.sock &

# build + run the stack (Postgres on 5432, app on 8000)
cd ai-chef
podman compose up -d --build

# optional: run the app on another port to avoid clashes
APP_PORT=8001 podman compose up -d

# stop everything
podman compose down        # keeps the pgdata volume
podman compose down -v     # also wipes the database
```

With the stack up, plans and orders persist to PostgreSQL — see
`GET /plans` and `GET /orders` on the containerized app (503 "Database not
configured" means `DATABASE_URL` isn't set; compose sets it automatically).

## LLM integration (Groq)

Set `GROQ_API_KEY` in `.env` to activate the LLM agents:

- **Orchestrator** classifies intents, **MenuPlanner** drafts meals — both via
  `llama-3.3-70b-versatile` (free tier), with automatic fallback to
  `llama-3.1-8b-instant`, then to the built-in recipe DB.
- InventoryChecker and Shopper stay deterministic by design.
- The active model is reported as `model` in the `/plan` response and shown
  in the UI on the "Pipeline complete" card.
