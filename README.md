# reel-recipes

[![CI](https://github.com/davyn1/reel-recipes/actions/workflows/ci.yml/badge.svg)](https://github.com/davyn1/reel-recipes/actions/workflows/ci.yml)

A searchable recipe app built from saved Instagram recipe reels, for cooking from a phone. Meta's Muse AI exports the reels as JSON. The app checks every record, imports the good ones, and sends incomplete ones to a review queue instead of guessing at what's missing.

**Try the demo: https://yums-recipes-demo.fly.dev** (invented recipes by invented creators, no login; it resets every day, so approve and reject freely).

## Version 1

- [x] Import a Muse export (safe to re-run: no duplicates)
- [x] API: browse, search by title or ingredient, view a recipe, review queue with approve/reject
- [x] Web app: browse and search, recipe view with a link to the reel, cook mode, review queue
- [x] Public demo on Fly.io, deployed by CI from `main`

See [docs/FEATURES.md](docs/FEATURES.md) for everything that works today, and its known limitations.

## Screens

All screenshots use the demo's invented recipes.

| Browse | Search | Recipe |
|---|---|---|
| ![Browse: recipe cards with creator, ingredient count and tags](docs/screenshots/browse.png) | ![Search for "tomato": matches in titles and ingredients](docs/screenshots/search.png) | ![Recipe: serves, prep and cook tiles, Start cooking, Open the reel, and a link to the glaze from the same reel](docs/screenshots/recipe.png) |

| Cook mode | Finished | Review |
|---|---|---|
| ![Cook mode: one step at large size, with the ingredients it names and their amounts](docs/screenshots/cook.png) | ![Finished: "All 5 steps done. Enjoy it." with Open the reel](docs/screenshots/cook-finished.png) | ![Review: why a recipe was held back, "Not stated" tiles, and "Check this" on what the reason is about](docs/screenshots/review.png) |

On a laptop the recipe page puts ingredients and steps side by side:

![Recipe page at desktop width](docs/screenshots/desktop-recipe.png)

## How it works

1. **Export.** Muse writes saved reels as JSON: title, creator, ingredients (item, quantity, unit, notes), steps, servings, times, tags. Its output is inconsistent, so nothing is trusted blindly.
2. **Import** (`backend/app/importer/`). Every record is validated with Pydantic. Only records that aren't objects or have no reel link are rejected, with a reason. Everything else is kept as far as it can be read: quantities like `1 1/2` or `6-7` keep their text plus a parsed min/max, units are normalized from a table (tbs, tbsp, tablespoon → tbsp), and the original JSON is stored untouched for checking Muse's accuracy later. Missing values stay missing; nothing is invented. Re-importing never duplicates (reel link plus title).
3. **Review.** A recipe with no ingredients, no steps, mostly missing quantities, or servings and times that can't be read is held back with a plain reason. It shows up in browse only once approved.
4. **API** (`backend/app/api/`, FastAPI on SQLite). Browse (imported and approved recipes, paged), search by title or ingredient (singular and plural find each other: "tomatoes" finds "tomato"), one recipe in full, and the review queue with approve and reject. Schema changes go through Alembic migrations, so review decisions are never lost.
5. **Web app** (`frontend/`, React and TypeScript). Hash routes, no router or state library. It talks only to the API above.

## Design decisions

- **Phone at the stove first.** Big type, 44px+ tap targets, and a cook mode that shows one step at a time with the ingredients that step names, Back and Next in thumb reach, and the screen kept awake.
- **Missing is visible, never guessed.** A fact Muse didn't give shows as a dashed "Not stated" tile. An amount stays blank only when a note explains it ("to taste", "garnish").
- **Warm Soft UI.** Cream ground, white cards with soft warm shadows, terracotta for actions; Playfair Display for dish names, Karla for reading. Picked with the UI UX Pro Max library after a first, cobalt "tile wall" look was rejected. Details in [DESIGN.md](DESIGN.md).
- **Built and reviewed with the Impeccable design plugin**, including its finish review, with every flagged fix made.
- **No Instagram branding.** The app links to the original reel and nothing more.
- **Same reel, linked.** A reel often holds a dish plus its sauce as separate recipes; each links to the others.
- **The API never changed for the UI.** The frontend works around what the API offers (for example, finding same-reel recipes by paging the list).
- **Private by default.** Real exports and databases are gitignored, kept out of Docker builds, and blocked by a pre-commit hook. Tests, screenshots and the demo use invented data only.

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

## Public demo (Fly.io)

The demo is a second Fly app, `yums-recipes-demo` (`fly.demo.toml`), built from the same image with `REEL_RECIPES_DEMO=true`: no password, and a throwaway database refilled from `demo/demo_export.json` on every start and every 24 hours (`backend/app/demo.py`). CI deploys it after every passing push to `main`. Setup, once:

```
fly apps create yums-recipes-demo
fly tokens create deploy --app yums-recipes-demo --expiry 8760h   # store as the FLY_DEMO_API_TOKEN repo secret
```

## Hosting it for yourself (Fly.io)

To use the app on your phone anywhere, with your PC off, it runs on Fly.io (`fly.toml`, `Dockerfile`). FastAPI serves the API and the built frontend on one port (`backend/app/hosted.py`), behind a password: the browser asks once and remembers it. The API itself has no login, so the hosted app refuses to start without one. It sleeps when idle and wakes on the next visit in a second or two.

Once, from the repo root (`fly auth login` first, if needed):

```
fly apps create yums-recipes
fly volumes create recipes_data --region sjc --size 1
fly secrets set REEL_RECIPES_PASSWORD="<a long password, 12+ characters>" --stage
fly tokens create deploy --app yums-recipes --expiry 8760h | gh secret set FLY_API_TOKEN
```

In Windows PowerShell, piping one program into another changes the token on the way; pass it as a trimmed value instead: `$t = (fly tokens create deploy --app yums-recipes --expiry 8760h | Out-String).Trim(); gh secret set FLY_API_TOKEN --body $t`.

From then on, every push to `main` deploys itself once CI passes (`.github/workflows/ci.yml`). The deploy token lasts a year; renew it with the last command. `fly deploy` from your own PC also works, unless antivirus HTTPS scanning gets in the way.

Your database never goes into the image (`.dockerignore` leaves out `data/` and every `.db`). It moves between your PC and the hosted app with `app.sync` (from `backend/`):

```
.venv/Scripts/python -m app.sync push      # first time: upload data/reel-recipes.db (add --force: nothing to compare with yet)
.venv/Scripts/python -m app.sync pull      # hosted copy -> data/reel-recipes.db
.venv/Scripts/python -m app.sync status
```

After that, the hosted copy is the main one: it holds the decisions you make on your phone.

**New exports arrive by themselves**: Muse posts each one to the app's upload endpoint, `POST /api/import`, with a secret upload token, and the app imports it as it arrives (backing up the database first). Recipes that need review wait in the review queue. The token can only add recipes; it opens nothing else, and uploads are off until it's set. Set it once, in PowerShell; this makes a random token, sets it on Fly and leaves it on your clipboard to paste into Muse's task:

```powershell
$b = New-Object byte[] 32; [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b); Set-Clipboard ([Convert]::ToBase64String($b) -replace '[+/=]',''); Remove-Variable b
fly secrets set "REEL_RECIPES_IMPORT_TOKEN=$((Get-Clipboard -Raw).Trim())" --app yums-recipes
```

Then give Muse's task the address `https://yums-recipes.fly.dev/api/import`, the header `Authorization: Bearer <token>` and the export as a JSON body (`Content-Type: application/json`). To try it by hand: `curl -X POST https://yums-recipes.fly.dev/api/import -H "Authorization: Bearer <token>" -H "Content-Type: application/json" --data-binary "@recipes.json"`.

**To add an export by hand** instead, save it in `data/` and publish it (from `backend/`):

```
.venv/Scripts/python -m app.publish --dry-run   # check and preview only
.venv/Scripts/python -m app.publish             # every data/*.json, or name files
```

Publish is the data pipeline. It runs from your PC, not GitHub Actions, because real exports never go through the public repo. It validates the files (a broken one stops everything before anything is sent), previews the import against a fresh copy of the hosted database, and stops if nothing is new. Then it backs up the hosted database on the server (keeping the last 5), imports there in one transaction, and refreshes your local copy. Because the import happens on the server, decisions made on your phone are never copied over.

`app.sync` is still there to work on a copy by hand: **pull, import, push**. Push refuses if the hosted copy changed since your last pull (you approved something on your phone meanwhile), so it never overwrites those decisions; pull again, re-import, and push. Pull refuses to drop an import you haven't pushed. Each one keeps the copy it replaces in `data/backups/`.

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
