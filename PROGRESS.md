# AI-Chef Progress

Goals:

1. Move the pantry from `backend/db/pantry.json` to PostgreSQL.
2. Make the Orchestrator handle more than meal-plan requests.

Last updated: 2026-12-30

## Status

| Step | What | Status |
|---|---|---|
| 1 | Read the code and note how it works | Done |
| 2 | Add a `PantryItem` table (model + tests) | Done (34 tests passed in GitHub Actions) |
| 2b | Built-in recipe fallback, more vegan rules, non-blocking Groq calls | Done, tested in GitHub Actions |
| 2c | Safe handling of bad Groq answers, 20-second limit, vegan versions | Done, tested in GitHub Actions |
| 3 | Copy the items from `pantry.json` into the table, once | Next |
| 4 | Make `InventoryChecker` read and write the table | Planned |
| 5 | Teach the Orchestrator new intents | Planned |
| 6 | Add an endpoint that runs the agent the Orchestrator picks | Planned |
| 7 | Use a small model for routing and a bigger one for planning | Planned |
| 8 | Update the README, API docs and CI | Planned |

## Step 1: what the code does today

- `POST /plan` runs: Orchestrator -> MenuPlanner -> PlanValidator -> InventoryChecker -> Shopper.
- `backend/db/database.py` already connects to PostgreSQL with SQLAlchemy.
- Plans and orders are saved in PostgreSQL. The pantry is still a JSON file.
- The database is optional. Without `DATABASE_URL` the app still runs.

### Problems found (none fixed yet)

1. `/plan` calls the Orchestrator but only uses its answer as a label. The same
   agents run whatever it returns.
2. Without a Groq key, routing is a case-sensitive word match. "Meal plan please",
   "what's in my pantry?" and "add 6 eggs" all raise `ValueError: Unknown intent`.
3. Pantry updates read the whole file, change it and write it back. Two requests
   at the same time can lose an update.
4. In Docker the pantry file is inside the app container, not in a volume, so
   changes are lost when the container is recreated.
5. `openai` is missing from `backend/requirements.txt`. Without that package,
   `backend/agents/llm.py` crashes on import (`OpenAI | None` becomes `None | None`).
6. `frontend/node_modules` is committed to git (3,328 files).

## Step 2: the pantry table

- `backend/db/models.py`: new `PantryItem` model, table `pantry_items`.
  - `name` is unique, so each item has one row.
  - `quantity` cannot be negative. 0 is allowed and means out of stock.
- `tests/test_pantry_model.py`: 5 tests, using SQLite.
- The app still uses `pantry.json`. That changes in step 4.

### To remember for steps 3 and 4

- Loading the JSON twice must not reset quantities.
- Quantity 0 must count as missing (today any listed item counts as in stock).
- "Eggs" and "eggs" are different names to the database, so clean names before saving.
- Add stock inside the database (`quantity = quantity + n`), not in Python.
- `tests/test_api.py` uses the pantry without a database, so it must be updated.

## Step 2b: planner and validator fixes

- If the second plan also fails the diet rules, the built-in recipes are used.
  They are checked too. The response has `validation.fallback: true`.
- Vegan rules now also reject paneer, ghee, feta and bacon.
- Groq calls in `/plan` run in a separate thread, so other requests are not
  frozen while Groq is thinking.
- "tomatoes" and "potatoes" now match "tomato" and "potato". Before this, a
  built-in Mediterranean recipe failed its own diet rules.

## Step 2c: safer Groq calls

- A badly shaped Groq answer no longer crashes `/plan`. If a meal is broken, or
  there are too few meals, the built-in recipes are used.
- Each Groq call stops after 20 seconds. Then the smaller model is tried, then
  the built-in recipes or simple routing rules.
- 12 vegan versions are allowed, such as "vegan feta" and "tempeh bacon". Only
  these exact names match.
- Tests never use the real Groq key.

### Known gaps (not fixed yet)

- The vegan rules do not reject parmesan, mozzarella, cheddar, ham or cod.
- When MenuPlanner itself uses the built-in recipes, the response still shows
  the Groq model name.
- If Groq is completely down, `/plan` can take about 80 seconds (4 calls).
- `backend/requirements.txt` does not list `openai`.

## Decisions

- Purpose of the project: hands-on orchestration practice.
- If the database is off, the pantry shows a clear error (no JSON fallback).
- New requests: view pantry, add item, order groceries, show past plans. Backend only for now.
- Code goes to the `feature/postgres-pantry` branch. `master` is not touched, because pushing to it updates the live Render site.

## Open question

- Which PostgreSQL database will the live Render site use? (needed before step 4 goes live)

## Test status

- The table rules, written as SQL, were checked on a temporary PostgreSQL 16:
  duplicates and negative quantities were rejected, and two overlapping "+1"
  updates took eggs from 12 to 14.
- The Python tests run in GitHub Actions on every push.

## Interview questions

1. Why is a PostgreSQL table safer than a JSON file when two users update the
   pantry at the same moment?
   - A unique key keeps one row per item. Row locks make the second update wait
     for the first, so with `SET quantity = quantity + 1` no update is lost.
2. Why put the `quantity >= 0` rule in the database when Python can check it too?
   - Python only checks data that passes through that code. The database checks
     every write, from any script, service or person.
3. `/plan` is an `async` function. Why did a normal (synchronous) Groq call
   inside it freeze the server for other users? (Not answered yet)
4. Groq is down. Why is a time limit plus a fallback better than waiting or
   showing an error? (Not answered yet)
