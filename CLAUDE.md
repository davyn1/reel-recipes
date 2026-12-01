# reel-recipes

A searchable recipe app built from Instagram recipe reels saved by the owner. Meta's Muse AI exports the saved reels as JSON (`data/recipes*.json`). The app imports them into SQLite and serves them through FastAPI to a React frontend. Single user, runs locally.

A spinoff of reel-map (`D:\Projects\food-map`, GitHub `davyn1/reel-map`). Its import patterns are copied and adapted here, never imported from it.

After finishing a feature or changing tests, CI, or deployment, update docs/FEATURES.md to match.

## Stack

- Backend: Python 3.12, FastAPI, SQLAlchemy 2.0, SQLite, Pydantic (record validation), pytest
- Frontend (from milestone M4): React 18, TypeScript, Vite

## Export format (Muse)

A JSON list of recipe objects: `reel_url`, `title`, `creator`, `ingredients` (list of `{item, quantity, unit, notes}`), `steps` (ordered list of strings), `servings`, `prep_minutes`, `cook_minutes`, `tags`. Unknown values are `null`. Muse output is inconsistent, so never trust it blindly.

## Import rules

- Validate every record with the Pydantic schema. Records that are structurally invalid are **rejected**, with a clear reason.
- Records missing ingredients, quantities or steps go to the **review queue**. Never fill in or invent missing data.
- Deduplicate by normalized reel URL. Importing the same export twice must not create duplicates.
- A file that isn't valid JSON stops the import with its line and column, and nothing is written.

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
```
