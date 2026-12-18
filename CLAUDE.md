# reel-recipes

A searchable recipe app built from Instagram recipe reels saved by the owner. Meta's Muse AI exports the saved reels as JSON (`data/*.json`). The app imports them into SQLite and serves them through FastAPI to a React frontend. Single user, runs locally.

A spinoff of reel-map (`D:\Projects\food-map`, GitHub `davyn1/reel-map`). Its import patterns are copied and adapted here, never imported from it.

After finishing a feature or changing tests, CI, or deployment, update docs/FEATURES.md to match.

## Stack

- Backend: Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic, SQLite, Pydantic (record validation), pytest
- Frontend: React 18, TypeScript, Vite, Vitest + Testing Library (`frontend/`), hash routes as in reel-map, no router or state library

## Export format (Muse)

A JSON list of recipe objects: `reel_url`, `title`, `creator`, `ingredients` (list of `{item, quantity, unit, notes}`), `steps` (ordered list of strings), `servings`, `prep_minutes`, `cook_minutes`, `tags`. Unknown values are `null`. Muse output is inconsistent, so never trust it blindly.

Seen in the first real export: Muse also sends `source` (`"caption"` or `"mixed"`), which is kept. Quantities and servings come as strings (`"1 1/2"`, `"6-7"`, `"4-6"`), notes often carry metric amounts (`"150g, shredded"`), and one reel often holds a main recipe plus its sauce or glaze, as separate records with the same `reel_url`.

## Import rules

- Validate every record with the Pydantic schema (`importer/schema.py`). **Reject** only records that aren't objects or have no `reel_url`, with a clear reason. Read everything else as far as possible. Never fill in or invent missing data.
- `null` and `""` both mean unknown. Strip strings. Tags are kept as written (for display) plus `tags_normalized`, lowercase without repeats (for search).
- Quantities may be numbers or strings. Keep the text as given, plus `min`/`max` when it parses (`importer/amounts.py`): decimals, fractions, mixed numbers (`1 1/2`, `1-1/2`), `½`, and ranges (`2-3`, `2 to 3`). Otherwise min/max are null. Servings parse the same way (`4-6`, `serves 4`). Prep and cook times parse to minutes (`30`, `1 hr`, `1h 30m`, `1.5 hours`, `10-15 min`). Anything else keeps its text and is flagged.
- Units: keep the unit as written, plus `unit_normalized` from the table in `importer/units.py` (tbs/tbsp/tablespoon → tbsp, lb/lbs/pound → lb, …). Units not in the table stay unnormalized (flag `unit_not_recognized`); add them to the table rather than guessing.
- Never deduplicate ingredients within a recipe: the same item can appear twice for different uses.
- Prep and cook times come only from `prep_minutes` / `cook_minutes`. Never derive them from the steps; keep them null unless stated.
- "To taste" ingredients are valid: no numeric quantity, with the phrase kept in notes.
- **Review** (`importer/flags.py`, `REVIEW_FLAGS`) only when the recipe has no ingredients, no steps, most ingredients (more than half) have no quantity and no excusing note. Only notes saying "to taste", "optional", "to serve"/"for serving" or "garnish" excuse a missing quantity; any other note ("for coating", "shown in video") or a unit does not, or servings or a time can't be read. Other flags (no title, ingredient without an item, unreadable list entries, quantities with no numeric value) are for information only.
- One reel can hold several recipes: reels to recipes is one-to-many. Deduplicate on normalized reel URL plus normalized title (`Recipe.dedupe_key`). Importing the same export twice must not create duplicates.
- Keep each record's original JSON exactly as Muse sent it, for the later accuracy check (`recipes.raw_json`, with `source_file` and `source_index`; rejected records too, in `rejected_records`).
- Store every normalized value next to its original (quantity text plus min/max, unit plus `unit_normalized`, ingredient item plus `item_normalized`, tag plus `tag_normalized`).
- A recipe already stored (same reel and title) is skipped on import, keeping the first one and any review decision. Flagged recipes are stored with `review_status` pending, approved or rejected, plus `review_reason`.
- Schema changes go through an Alembic migration (`backend/migrations/`), never by deleting the database: it holds review decisions. `tests/test_migrations.py` fails if `app/models.py` and the migrations disagree.
- A file that isn't valid JSON stops the import with its line and column, and nothing is written. Exports are every `data/*.json` file: a JSON list, or `{"recipes": [...]}`.

## Personal data

- Real exports live in `data/`, which is gitignored along with `.env` and SQLite files. Never commit real export data.
- Tests use fake fixture data only, never files from `data/`.
- The pre-commit hook in `.githooks/` blocks staged personal files. Enable it once per clone: `git config core.hooksPath .githooks`.

## Git workflow

- Small commits, one logical change each, with messages that say what changed and why.
- Before every commit, check `git diff --cached --name-only` for anything from `data/`, `.env` or other personal files.
- Push after each feature is finished and its tests pass.

## How to run

```
# backend (from backend/)
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000

# tests (from backend/)
.venv/Scripts/python -m pytest -q

# frontend (from frontend/): dev server on 5173, proxies /api to 8000
npm install
npm run dev
npm run typecheck && npm test && npm run build

# import (from backend/): dry run, import into data/reel-recipes.db, review queue
.venv/Scripts/python -m app.importer.check --each
.venv/Scripts/python -m app.importer.run
.venv/Scripts/python -m app.review [approve|reject|pending ID ...]

# hosted on Fly.io as yums-recipes: CI deploys every push to main that passes; setup in README
# (fly deploy from this PC fails: Avast's HTTPS scanning breaks the build connection)
# new exports to the hosted app (from backend/): check, preview, back up, import on the server
.venv/Scripts/python -m app.publish [--dry-run] [FILE ...]
# database to and from the hosted app (from backend/): pull, import, push
.venv/Scripts/python -m app.sync [pull|push|status]

# accuracy check (from backend/): copies to verify in data/verified/, then the score
.venv/Scripts/python -m app.accuracy init --all
.venv/Scripts/python -m app.accuracy report
```
