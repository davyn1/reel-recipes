# reel-recipes

[![CI](https://github.com/davyn1/reel-recipes/actions/workflows/ci.yml/badge.svg)](https://github.com/davyn1/reel-recipes/actions/workflows/ci.yml)

A searchable recipe app built from saved Instagram recipe reels. Meta's Muse AI exports the reels as JSON. The app checks every record, imports the good ones, and sends incomplete ones to a review queue instead of guessing at what's missing.

Status: version 1 works end to end on your own machine. See [docs/FEATURES.md](docs/FEATURES.md) for what works today.

## Version 1

- [x] Import a Muse export (safe to re-run: no duplicates)
- [x] API: browse, search by title or ingredient, view a recipe, review queue with approve/reject
- [x] Web app for all of the above

With the server running, the API is described at http://localhost:8000/docs.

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

Then, in a second terminal, from `frontend/` (Node 20 or later):

```
npm install
npm run dev
```

Open http://localhost:5173. The web app talks to the backend on port 8000. Frontend checks: `npm run typecheck`, `npm test`, `npm run build`.

## Hosting it (Fly.io)

To use the app on your phone anywhere, with your PC off, it runs on Fly.io (`fly.toml`, `Dockerfile`). FastAPI serves the API and the built frontend on one port (`backend/app/hosted.py`), behind a password: the browser asks once and remembers it. The API itself has no login, so the hosted app refuses to start without one. It sleeps when idle and wakes on the next visit in a second or two.

Once, from the repo root (`fly auth login` first, if needed):

```
fly apps create yums-recipes
fly volumes create recipes_data --region sjc --size 1
fly secrets set REEL_RECIPES_PASSWORD="<a long password, 12+ characters>" --stage
fly tokens create deploy --app yums-recipes --expiry 8760h | gh secret set FLY_API_TOKEN
```

From then on, every push to `main` deploys itself once CI passes (`.github/workflows/ci.yml`). The deploy token lasts a year; renew it with the last command. `fly deploy` from your own PC also works, unless antivirus HTTPS scanning gets in the way.

Your database never goes into the image (`.dockerignore` leaves out `data/` and every `.db`); upload it to the volume separately, then restart so the app opens the new file:

```
fly ssh sftp put data/reel-recipes.db /data/upload.db
fly ssh console -C "mv /data/upload.db /data/reel-recipes.db"
fly apps restart yums-recipes
```

After that, the hosted copy holds your review decisions. To import a new export, fetch it first (`fly ssh sftp get /data/reel-recipes.db data/reel-recipes.db`), import locally, then upload it again as above, so decisions made on your phone aren't overwritten.

## Your data

Put real Muse exports in `data/` (gitignored), then from `backend/`:

```
.venv/Scripts/python -m app.importer.check --each   # dry run: what would happen to each record
.venv/Scripts/python -m app.importer.run            # import into data/reel-recipes.db (safe to re-run)
.venv/Scripts/python -m app.review                  # flagged recipes waiting for review
.venv/Scripts/python -m app.review approve 3 7      # or: reject, pending
.venv/Scripts/python -m app.accuracy init --all     # copies of Muse's records to check by hand
.venv/Scripts/python -m app.accuracy report         # how accurate Muse was on the verified ones
```

For the accuracy check, correct each copy in `data/verified/` against its reel and set `"verified": true`; `python -m app.accuracy -h` explains how.

To try the app without your own data, run the API on made-up recipes instead (from the repo root):

```
backend/.venv/Scripts/python demo/serve.py
```

After cloning, turn on the hook that refuses commits of personal files:

```
git config core.hooksPath .githooks
```
