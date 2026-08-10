# AI‑Chef Planner Quick‑Start

## 1️⃣ Clone & Install

```bash
git clone https://github.com/your‑username/ai‑chef.git
cd ai-chef
pip install -r backend/requirements.txt
```

## 2️⃣ Spin up PostgreSQL

```bash
docker-compose up -d db
```

## 3️⃣ Run AI‑Chef

```bash
chef          # prints “👩‍🍳 AI‑Chef ready! Use /plan to start.”
```

## 4️⃣ API Usage

### Endpoint

`POST /plan`

Send JSON:

```json
{
  "diet": "vegan",
  "days": 7
}
```

Response (stub):

```json
{
  "agent": "MenuPlanner",
  "plan": ["vegan meal 1", "vegan meal 2", ...]
}
```

See `backend/api/openapi.yaml` for the full OpenAPI spec.

## 5️⃣ Documentation

- **Architecture diagram**: `docs/architecture.png` (add later)
- **Release notes**: `RELEASE_NOTES.md`

Happy cooking! 🎉