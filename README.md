# reel-recipes

[![CI](https://github.com/davyn1/reel-recipes/actions/workflows/ci.yml/badge.svg)](https://github.com/davyn1/reel-recipes/actions/workflows/ci.yml)

A searchable recipe app built from saved Instagram recipe reels. Meta's Muse AI exports the reels as JSON. The app checks every record, imports the good ones, and sends incomplete ones to a review queue instead of guessing at what's missing.

Status: importing works (command line); the API and web app are next. See [docs/FEATURES.md](docs/FEATURES.md) for what works today.

## Planned for version 1

- Import a Muse export (safe to re-run: no duplicates)
- Browse recipes
- Search by title or ingredient
- View a recipe
- Review records with missing ingredients, quantities or steps

## Stack

Python 3.12 · FastAPI · SQLAlchemy 2.0 · Alembic · SQLite · Pydantic · pytest · React · TypeScript · Vite

## Quick start

From `backend/`:

```
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt   # on macOS/Linux: .venv/bin/pip
.venv/Scripts/python -m pytest -q
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000
```

Then open http://localhost:8000/api/health.

## Your data

Put real Muse exports in `data/` (gitignored), then from `backend/`:

```
.venv/Scripts/python -m app.importer.check --each   # dry run: what would happen to each record
.venv/Scripts/python -m app.importer.run            # import into data/reel-recipes.db (safe to re-run)
.venv/Scripts/python -m app.review                  # flagged recipes waiting for review
.venv/Scripts/python -m app.review approve 3 7      # or: reject, pending
```

After cloning, turn on the hook that refuses commits of personal files:

```
git config core.hooksPath .githooks
```
