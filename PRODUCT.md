# Product

<!-- impeccable:product-schema 1 -->

> Written without an interview: the owner asked for the frontend to be designed and built without approval steps. Facts come from the owner's brief and the repository; lines marked *(inferred)* are assumptions to confirm.

## Platform

web

## Users

One person, the owner: they save recipe reels on Instagram, export them with Meta's Muse AI, and cook from the result. They use the app mostly on a phone in the kitchen, propped up or held with one clean hand, glancing between the screen and the pan. Less often, at a desk, they browse the collection and review recipes the importer held back.

## Product Purpose

A personal, searchable recipe collection built from saved reels. Reels are hard to cook from: the recipe is spread over a caption, on-screen text and a video that won't hold still. The app turns each reel into a recipe you can search, read and follow, and keeps a link back to the reel for anything the extraction got wrong. Success: the owner reaches for this, not Instagram, when it's time to cook.

## Positioning

Every recipe is an extraction by an AI that can be wrong, kept next to exactly what the AI said and a link to the source reel. The app is honest about gaps: it never invents a quantity or time Muse didn't give, it shows what is missing, and it holds doubtful recipes for review instead of guessing.

## Operating Context

- Phone first, in a kitchen: wet or floury hands, the phone at arm's length, bright or mixed light *(inferred: lighting)*.
- Cooking means following steps in order while checking ingredients; the screen must stay awake and readable at a glance.
- Desk use: browsing, searching by title or ingredient, and the review queue after each import.
- Runs locally for a single user; no accounts, no sharing.

## Capabilities and Constraints

- Browse (paginated), search by title or ingredient, recipe view with a link to the original reel, cook mode, review queue (approve, reject, move back to waiting).
- Data comes from the existing FastAPI endpoints (`/api/recipes`, `/api/recipes/{id}`, `/api/review`, `POST /api/review/{id}`); the API is not to be changed for frontend work.
- Many recipes lack quantities, servings or times. Quantities may be ranges or text ("6-7", "a glug"); metric amounts often sit in notes. One reel can hold several recipes (a dish and its sauce).
- No images: the export has no photos or video frames, only text and the reel URL.
- Stack: React 18 with TypeScript and Vite, hash routes, no router or state library; Vitest. The frontend typecheck must pass in CI.

## Brand Commitments

- Name: Reel Recipes.
- No Instagram branding, logos or colours.

## Evidence on Hand

- Real exports and the database live in `data/` and are private: never in screenshots, demos, tests or commits. Demos and screenshots use fake fixture recipes with fake creators only.
- No photos, testimonials or other assets exist.

## Product Principles

1. The kitchen is the real screen: readable at arm's length, operable with one hand.
2. Show what Muse said and what it didn't; never fill a gap.
3. The reel is the source of truth, one tap away.
4. Quiet tool, not a magazine: the recipe is the content.

## Accessibility & Inclusion

Large type and touch targets for kitchen use; WCAG AA contrast; full keyboard use and screen-reader labels on the desk side; respects reduced motion *(inferred)*.
