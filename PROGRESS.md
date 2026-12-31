# AI-Chef Progress

Goals:

1. Move the pantry from `backend/db/pantry.json` to PostgreSQL.
2. Make the Orchestrator handle more than meal-plan requests.

Last updated: 2026-12-31

## Status

| Step | What | Status |
|---|---|---|
| 1 | Read the code and note how it works | Done |
| 2 | Add a `PantryItem` table (model + tests) | Done (34 tests passed in GitHub Actions) |
| 2b | Built-in recipe fallback, more vegan rules, non-blocking Groq calls | Done, tested in GitHub Actions |
| 2c | Safe handling of bad Groq answers, 20-second limit, vegan versions | Done, tested in GitHub Actions |
| 2d | More vegan rules, faster when Groq is down, correct model label | Done, tested in GitHub Actions |
| 3 | Copy the items from `pantry.json` into the table at startup | Done, tested in GitHub Actions |
| 4 | Make `InventoryChecker` read and write the table | Next |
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

## Step 2d: vegan rules, speed and model label

- Vegan rules now cover many more cheeses, meats and seafood, plus items such as
  dahi and keema. Commas and slashes no longer hide an item ("ham, diced").
- The Orchestrator uses keyword rules first and asks Groq only when the text is
  unclear. `/plan` no longer needs a Groq call for routing, so if Groq is down
  from the start the wait drops from about 80 to about 40 seconds.
- `validation.fallback` is true whenever the final plan came from the built-in
  recipes, so the response no longer names a Groq model for them.

### Known gaps (not fixed yet)

- The vegan rules are a word list, so an unlisted animal product can still pass.
- Some vegan foods are wrongly rejected, such as "tofu steak".
- If the smaller Groq model writes the plan, the response names the bigger one.
- If Groq fails in the middle of a request, `/plan` can take about 100 seconds.
- `backend/requirements.txt` does not list `openai`.

## Step 3: copy the pantry into PostgreSQL

- `backend/db/seed.py`: `seed_pantry()` reads `pantry.json`, cleans the names and
  adds the items that are not in the table yet (`ON CONFLICT DO NOTHING`).
- `init_db()` runs it each time the app starts. Existing quantities are never reset.
- If the file is broken, the app logs a warning and the database stays on.
- GitHub Actions now runs the seed tests on a real PostgreSQL 16 as well as SQLite.
- `TEST_DATABASE_URL` must point to an empty test database, because the tests
  delete its tables.

### To remember for step 4

- Until step 4, the app still changes only `pantry.json`. Quantities changed there
  after the first copy are not updated in the table.
- To remove an item, set its quantity to 0. A deleted row comes back at the next
  start if the item is still in `pantry.json`.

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
   inside it freeze the server for other users?
   - One event loop handles all requests, and it can only switch to another
     request at an `await`. A synchronous call never gives control back, so
     everyone waits. `run_in_threadpool` moves the call to another thread.
4. Groq is down. Why is a time limit plus a fallback better than waiting or
   showing an error?
   - The time limit stops one broken service from holding requests and threads.
     The fallback still gives the user a useful, checked plan.
5. Why use keyword rules first and Groq only for unclear requests?
   - Rules are instant, free and still work when Groq is down. Groq is slower and
     can fail, so it is kept for requests that the rules cannot understand.
6. The pantry is copied every time the app starts. Why does that not reset the
   quantities? (Not answered yet)
