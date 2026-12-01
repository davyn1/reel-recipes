# Features

## Summary

A searchable recipe app built from saved Instagram recipe reels, exported as JSON by Meta's Muse AI. Version 1 is in progress.

## Tech stack

- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0, SQLite, Pydantic (`backend/requirements.txt`)
- **Frontend:** not started yet (planned: React 18, TypeScript, Vite)
- **CI:** GitHub Actions, no secrets needed

## Features

| Feature | Files |
|---|---|
| Health check endpoint (`GET /api/health`) | `backend/app/main.py` |
| Reel URL normalization: `/p/`, `/reels/`, `/tv/`, a username prefix and query strings all map to `https://www.instagram.com/reel/<id>/` | `backend/app/importer/urls.py` |
| Number parsing without guessing: quantities (2, 1.5, 1/2, 1 1/2, 1-1/2, ½, ranges like 2-3 or 2 to 3), servings ("4-6", "serves 4"), and times in minutes ("30", "1 hr", "1h 30m", "1.5 hours", "10-15 min"); anything else stays text only | `backend/app/importer/amounts.py` |

## Tests

| Area | Files |
|---|---|
| API health check | `backend/tests/test_health.py` |
| Reel URL normalization | `backend/tests/test_urls.py` |
| Quantity, servings and duration parsing | `backend/tests/test_amounts.py` |

Tests use fake fixture data only.

## CI

`.github/workflows/ci.yml` runs the backend tests (Python 3.12) on every push and pull request. It needs no secrets. The frontend typecheck will be added once the frontend exists.

## Safeguards for personal data

- `data/`, `.env` and SQLite files are gitignored (`.gitignore`).
- A pre-commit hook refuses commits that stage any of them (`.githooks/pre-commit`; enable with `git config core.hooksPath .githooks`).
