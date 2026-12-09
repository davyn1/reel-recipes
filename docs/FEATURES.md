# Features

## Summary

A searchable recipe app built from saved Instagram recipe reels, exported as JSON by Meta's Muse AI. Version 1 works end to end: import, browse, search, recipe view and review, from the command line, the API and the web app.

## Tech stack

- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic, SQLite, Pydantic (`backend/requirements.txt`)
- **Frontend:** React 18, TypeScript, Vite, Vitest with Testing Library; Playfair Display and Karla (variable) self-hosted with Fontsource; lucide icons (`frontend/package.json`)
- **CI:** GitHub Actions; tests need no secrets, the deploy uses a Fly deploy token
- **Hosting:** Fly.io, one machine that sleeps when idle, SQLite on a volume (`fly.toml`, `Dockerfile`)

## Features

| Feature | Files |
|---|---|
| Health check endpoint (`GET /api/health`) | `backend/app/main.py` |
| Browse (`GET /api/recipes?page=1&page_size=20`): imported and approved recipes only, by title, with total and page count; each item has id, title, creator, reel URL, tags (as written and normalized) and ingredient count. Pending and rejected recipes appear only in the review queue. `page_size` is 1–100 |
| Search (`GET /api/recipes?q=tomato`): recipes whose title or any ingredient name contains the query, compared in normalized form (case, Unicode forms, punctuation and spacing ignored), so "Tomato" and "tomato" both find "Cherry Tomatoes"; same visibility, order and paging as browse. No plural matching yet ("tomatoes" doesn't find "tomato"), and accents count (ñ ≠ n) |
| Recipe view (`GET /api/recipes/{id}`): title, creator, link to the original reel, Muse's source, servings and prep/cook times (text as given plus min/max), ingredients in order (name, quantity, unit, each as written plus normalized; notes), steps, tags (as written and lowercase), flags and review status/reason. Pending and rejected recipes return 404 here |
| Review queue (`GET /api/review?status=pending`): flagged recipes waiting for a decision, oldest first, each in full (as in the recipe view) with its review reason and flags; `status` can also be `approved`, `rejected` or `all` | `backend/app/api/review.py` |
| Review decision (`POST /api/review/{id}` with `{"status": "approved" \| "rejected" \| "pending"}`): approved recipes join browse and search, rejected ones stay out but are kept, pending puts one back in the queue; the time is recorded and the decision survives reimports. 404 for no such recipe, 409 for a recipe that wasn't flagged | `backend/app/api/review.py`, `backend/app/review.py` | `backend/app/api/recipes.py`, `backend/app/api/schemas.py`, `backend/app/api/deps.py` |
| Reel URL normalization: `/p/`, `/reels/`, `/tv/`, a username prefix and query strings all map to `https://www.instagram.com/reel/<id>/` | `backend/app/importer/urls.py` |
| Number parsing without guessing: quantities (2, 1.5, 1/2, 1 1/2, 1-1/2, ½, ranges like 2-3 or 2 to 3), servings ("4-6", "serves 4"), and times in minutes ("30", "1 hr", "1h 30m", "1.5 hours", "10-15 min"); anything else stays text only | `backend/app/importer/amounts.py` |
| Recipe schema (Pydantic): rejects only records that aren't objects or have no reel_url; cleans the rest (null and "" mean unknown, strings stripped, tags kept as written for display plus a lowercase list without repeats for search; Muse's extra `source` field, "caption" or "mixed", is kept), keeps quantity/servings/time text as given with min/max when readable, notes fields in a shape it can't read, and never fills in missing data. A recipe is identified by its normalized reel URL plus its normalized title, since one reel can hold several recipes | `backend/app/importer/schema.py` |
| Export loader: reads every `data/*.json` (a JSON list, or `{"recipes": [...]}`); invalid JSON stops with the file, line and column and is never repaired; each rejected record is listed with its index and reason; kept records carry the original JSON as sent | `backend/app/importer/parse.py`, `backend/app/config.py` |
| Unit normalization: tbs/tbsp/tablespoon → tbsp, lb/lbs/pound → lb, cup/cups → cup, and so on, next to the unit as Muse wrote it; units not in the table (and ambiguous single letters like T/t) are left unnormalized and flagged for information | `backend/app/importer/units.py`, `backend/app/importer/schema.py` |
| Flags and review classification: a recipe needs review only with no ingredients, no steps, most ingredients lacking a quantity without an excusing note (only "to taste", "optional", "to serve"/"for serving" or "garnish" excuse it), or unreadable servings/times; other flags are informational. The review reason lists every blocking problem | `backend/app/importer/flags.py` |
| Database (SQLite, `data/reel-recipes.db` by default, `REEL_RECIPES_DB` to override): reels with one or more recipes each; ingredients, steps and tags in order; every normalized value next to its original (quantity text with min/max, unit as written with its normalized form, ingredient name as written with a normalized form for search, tag as written with lowercase); each recipe's record exactly as Muse sent it with its file and position; flagged recipes with a review status (pending, approved, rejected) and reason; rejected records with their reason and original JSON | `backend/app/models.py`, `backend/app/db.py`, `backend/app/config.py` |
| Schema migrations (Alembic, `backend/migrations/`): the database is upgraded to the latest migration whenever it is opened, keeping its data; a database made before migrations existed is adopted at the first migration. After changing `app/models.py`, add a migration with `alembic revision --autogenerate -m "..."` from `backend/` | `backend/app/db.py`, `backend/alembic.ini`, `backend/migrations/` |
| Import (`python -m app.importer.run [file] [--db PATH]`): validates every file before writing, then imports in one transaction; skips recipes already stored (same reel and title), keeping the first and any review decision, and says whether the skipped record was identical or different; stores each distinct rejected record once; so re-running an import changes nothing. Prints imported, flagged for review, rejected and skipped counts with a reason for each, plus database totals | `backend/app/importer/run.py` |
| Review queue CLI (`python -m app.review [list --all \| approve \| reject \| pending ID ...]`): lists pending recipes with reasons; sets a decision, or nothing if any id is wrong or wasn't flagged | `backend/app/review.py` |
| Check an export without importing (`python -m app.importer.check [file] [--flag FLAG] [--each]`): counts of ok / needs review / rejected / duplicates, each rejected record with its reason, duplicates (same reel and title), and the recipes under each flag; `--each` lists every record in file order as imported, needs review (with the reason), duplicate or rejected (with the reason), with how many ingredients lack an excused quantity | `backend/app/importer/check.py` |
| Accuracy check (`python -m app.accuracy init ID ... \| --all`, then `report`): `init` copies each stored recipe's original Muse record to `data/verified/` (gitignored; `REEL_RECIPES_VERIFIED_DIR` to override) with `"verified": false`, never overwriting a file. The owner corrects a copy against its reel and marks it verified. `report` runs both through the import schema and marks every ingredient (paired by normalized name), quantity (parsed min/max), unit (normalized), step (in order, similar text and the same numbers) and servings/prep/cook value as correct, wrong, missed or invented; values unknown on both sides aren't scored. It prints accuracy per category (correct share of scored values), a split by Muse's `source` when there's more than one, and what Muse got wrong in each recipe. Notes, title, creator and tags aren't scored | `backend/app/accuracy/score.py`, `backend/app/accuracy/__main__.py` |

### Web app (`frontend/`)

| Feature | Files |
|---|---|
| App shell: hash routes (`#/`, `#/?q=…&page=…`, `#/recipe/{id}`, `#/recipe/{id}/cook?step=…`, `#/review?status=…`) so every view survives a reload; a sticky cream header with the Review link showing how many recipes are waiting, and the search box on the browse page; skip link; scrolls to the top on each new page | `frontend/src/App.tsx`, `frontend/src/routes.ts`, `frontend/src/main.tsx` |
| Typed API client mirroring the backend schemas; an unreachable server and API errors become plain messages | `frontend/src/api.ts`, `frontend/src/useLoad.ts` |
| Browse and search: your recipes (imported and approved) as tiles with creator, ingredient count and tags (plain muted text, not chips: search doesn't cover tags, so they aren't links), 20 per page; the search box on the band searches titles and ingredients once typing pauses and keeps the query in the URL; empty results, an empty collection and server errors each say what to do next | `frontend/src/pages/BrowsePage.tsx`, `frontend/src/components/SearchField.tsx` |
| Recipe page: serves, prep and cook on their own tiles, with an empty dashed tile (outline only, no fill or shadow) saying "Not stated" where Muse gave nothing (never guessed), wrapping onto two lines in narrow tiles; Start cooking and Open the reel; ingredients as Muse wrote them with amounts in an aligned column of tiles (a dashed tile saying "Not stated" when Muse gave no amount, a blank cell, not dashed, when a note like "to taste" or "garnish" explains it); times never split a number from its unit, numbered steps, tags, creator. "Show parsed values" reveals how each ingredient was read (range, normalized unit, search name). Pending and rejected recipes point to the review page | `frontend/src/pages/RecipePage.tsx`, `frontend/src/components/IngredientList.tsx`, `frontend/src/format.ts` |
| Cook mode (`#/recipe/{id}/cook`): the whole screen, one step at a time at display size; a row of numbered step markers (wrapping on long recipes) shows progress and jumps on tap; under each step, the ingredients it names with their amounts (whole names only, longer names first, so "dark soy sauce" never shows plain soy sauce's amount); Back and Next in thumb reach (on phones the step's ingredient rows drop to one line each, notes left to "All ingredients", and the bar slims, so they stay above it; small or short phones also get smaller step text and a two-line title), plus arrow keys and a sideways swipe; all ingredients one tap away, docked with Back and Next; a finished screen; keeps the screen on where the browser allows (Wake Lock API); steps replace the URL, so Back leaves cook mode; recipes without steps point to the reel | `frontend/src/pages/CookPage.tsx`, `frontend/src/useWakeLock.ts`, `frontend/src/format.ts` |
| Review page: waiting recipes with why each was held back (on a dashed tile until decided, then green or red), and the part of the card that reason is about marked "Check this" (the Serves, Prep or Cook tile, or the Ingredients or Steps heading; `frontend/src/reviewFields.ts` maps the importer's review phrases, and an unknown phrase marks nothing), their fact tiles (showing what's missing), ingredients, steps and a link to check against the reel, first in reading and tab order with the decision buttons grouped apart (beside it on wide screens; below it on a phone, Approve and Reject side by side in equal halves down to 320px); Approve, Reject, Move back to waiting, each described by the recipe's name for screen readers; a decided recipe turns into a short row in its place ("Approved … Open it · Undo") that takes focus, Undo brings the full card back, a failed decision is reported on the card, and the list reloads only on a tab change; "Show parsed values" per card; tabs for approved and rejected recipes | `frontend/src/pages/ReviewPage.tsx`, `frontend/src/reviewFields.ts` |
| Design: Soft UI Evolution on warm food tones, chosen with the UI UX Pro Max library: cream ground, white cards with soft warm shadows, terracotta for actions and the current place, dashed empty cards saying "Not stated" for anything Muse didn't give; Playfair Display for dish names, Karla for reading; 44px+ touch targets, visible keyboard focus, reduced motion respected. The design system is in `DESIGN.md`, product context in `PRODUCT.md` | `frontend/src/styles/` |

## Known limitations

- **Re-exported recipes with changed content are skipped.** When a later export holds a recipe with the same reel and title as one already stored but different content (Muse re-read the reel, or fixed a quantity), the import keeps the stored version and only reports the new one as skipped ("different content; the first one is kept"). A later version should route these to the review queue as proposed updates, showing the stored and new versions side by side, so the owner can accept or decline the change.
- Search has no plural matching: "tomatoes" doesn't find "tomato" (though "tomato" finds "tomatoes").

## Tests

| Area | Files |
|---|---|
| API health check | `backend/tests/test_health.py` |
| Hosted app: every path but the health check refused without the right password (malformed and wrong credentials too), the password opens the API and frontend, refuses to start without a 12+ character password or a built frontend | `backend/tests/test_hosted.py` |
| Browse: only imported and approved recipes, summary fields, pagination without gaps or repeats, bad paging refused | `backend/tests/test_api_browse.py`, API fixture in `backend/tests/conftest.py` (a fresh database holding the fake sample) |
| Search: title and ingredient matches regardless of case and punctuation, partial words, accents, pending and rejected recipes never found, LIKE wildcards treated literally, paging | `backend/tests/test_api_search.py` |
| Recipe view: every field, ranges and unknown values as stored, pending/rejected recipes 404, approved recipes show their review, bad ids | `backend/tests/test_api_recipe.py` |
| Review queue: pending recipes with reasons, complete items, decided recipes listed by status, unflagged recipes never included; approving moves a recipe into browse, rejecting keeps it out, undoing, decision time stored, 404/409/422 change nothing | `backend/tests/test_api_review.py` |
| API database engine: simultaneous first requests share one engine, migrated once (they crashed Alembic before) | `backend/tests/test_api_engine.py` |
| Reel URL normalization | `backend/tests/test_urls.py` |
| Quantity, servings and duration parsing | `backend/tests/test_amounts.py` |
| Recipe schema: rejection reasons, cleaning, unreadable shapes, dedup key, repeated ingredients kept, times never taken from steps | `backend/tests/test_schema.py`, helpers in `backend/tests/conftest.py` |
| Export loader: parse errors, rejections, wrapper, encodings, file discovery | `backend/tests/test_parse.py` |
| Unit normalization | `backend/tests/test_units.py` |
| Flags, "to taste" handling, the "most ingredients" boundary, review vs. information flags | `backend/tests/test_flags.py` |
| Import: sorting the sample into imported / flagged / rejected / skipped, importing twice leaves every table's row count unchanged, review decisions survive a reimport, original and normalized values stored, raw JSON kept exactly (key order too), a broken file writes nothing, CLI summary | `backend/tests/test_import.py` |
| Migrations: a new database reaches the latest revision, migrations match the models, a pre-migration database is adopted with its data, 0002 fills in normalized ingredient names for existing rows | `backend/tests/test_migrations.py` |
| Review CLI: listing, approve / reject / back to pending, bad ids change nothing | `backend/tests/test_review.py` |
| Check CLI against a fake sample export (several recipes from one reel, a duplicate, review cases, rejections) | `backend/tests/test_check.py`, `backend/tests/fixtures/sample_export.json` |
| Accuracy scoring: identical records all correct, ingredient pairing by normalized name and duplicates, quantities by parsed value, units by normalized name, steps in order with numbers checked, servings and times, both-unknown left out, totals | `backend/tests/test_accuracy_score.py` |
| Accuracy CLI: init copies the record unverified, never overwrites (even a broken file), unknown ids write nothing; report with nothing verified, scores verified files and matches a corrected title, lists files it can't score | `backend/tests/test_accuracy_cli.py` |

Frontend (Vitest, a fake backend answering `fetch` from made-up recipes, `frontend/src/test/fakeApi.ts`):

| Area | Files |
|---|---|
| Formatting: ranges, stated times, amounts as written, which ingredients a step names (singular/plural, longer names first, an item listed twice, whole names only) | `frontend/src/format.test.ts` |
| Routes: parsing (cook mode and its step included) and links round-trip | `frontend/src/routes.test.ts` |
| Browse and search: only visible recipes, search after a typing pause with the query in the URL, search on load, no-match and empty states, paging, server down, waiting count | `frontend/src/pages/BrowsePage.test.tsx` |
| Recipe page: every field with original text, fact tiles with "Not stated", the cook and reel links, parsed values, not-in-collection message, missing ingredients and steps (no Start cooking), "Not stated" amounts unless a note excuses them | `frontend/src/pages/RecipePage.test.tsx` |
| Cook mode: starts on step 1 without the app header, the step's ingredients with amounts or "Not stated", next/back/tile taps without adding history, arrow keys, finishing (actions in the bottom bar, a one-step recipe without "All 1 steps") and starting again, all ingredients, no steps, not in the collection, the screen wake lock | `frontend/src/pages/CookPage.test.tsx` |
| Review page: reasons and the "Check this" marker on what each is about (also unit-tested in `reviewFields.test.ts`), the reel check before the decision buttons, approve (request sent, confirmation row in place with focus, count updated), reject and undo (card back with focus), moving a decided recipe back and undoing it, per-card parsed values, tabs, empty queue, failed decision shown on the card, each decision button described by its recipe | `frontend/src/pages/ReviewPage.test.tsx`, `frontend/src/reviewFields.test.ts` |

Tests use fake fixture data only.

## CI

`.github/workflows/ci.yml` runs on every push and pull request, with no secrets: the backend tests (Python 3.12), and the frontend typecheck, tests and production build (Node 22, installed from the lockfile). On a push to `main`, once both pass, a deploy job runs `flyctl deploy --remote-only` (the `superfly/flyctl-actions/setup-flyctl` action, pinned by commit) with the `FLY_API_TOKEN` repository secret, a deploy token for `yums-recipes` only. Pull requests never reach it. Deploys are never cancelled halfway: runs on `main` aren't cancelled by newer pushes, and deploys queue one at a time. It uses the v7 releases of `actions/checkout`, `setup-python` and `setup-node`, which run on Node 24.

## Hosting

The app runs on Fly.io as `yums-recipes` (https://yums-recipes.fly.dev) so it works on a phone anywhere (setup in the README). CI deploys every push to `main` that passes its checks; deploys run on GitHub's and Fly's servers because Avast's HTTPS scanning on the owner's PC breaks `fly deploy` from there. `backend/app/hosted.py` serves the API (`app.main`, unchanged) and the built frontend on one port, and asks for HTTP Basic auth with the password in the `REEL_RECIPES_PASSWORD` secret (any username) on every request except `/api/health`, which Fly's health checks use. It refuses to start without a password of at least 12 characters, or without a built frontend. The `Dockerfile` builds the frontend (Node 22) and the server (Python 3.12) remotely; the database lives on the `recipes_data` volume at `/data`, uploaded separately, so it survives deploys. Tests: `backend/tests/test_hosted.py` (everything but the health check refused without the right password, malformed credentials refused, the password opens the API and frontend, refusing to start without a password or build).

## Safeguards for personal data

- `data/` (exports, the database and hand-verified recipes), `.env` and SQLite files are gitignored (`.gitignore`).
- They are also kept out of the Fly build (`.dockerignore`); the hosted database is uploaded straight to its volume and sits behind the password.
- A pre-commit hook refuses commits that stage any of them (`.githooks/pre-commit`; enable with `git config core.hooksPath .githooks`).
- Demos and screenshots run on made-up recipes with fake creators: `backend/.venv/Scripts/python demo/serve.py` rebuilds a gitignored `demo/demo.db` from `demo/demo_export.json` and serves the API on port 8000, with held-back recipes in every review state.
