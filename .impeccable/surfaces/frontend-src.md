---
version: 1
slug: "frontend-src"
primary_target: "frontend/src"
related_targets: []
---

# Reel Recipes web app

Scope: the whole frontend (`frontend/src`): browse and search, recipe view, cook mode, review queue. Mode: Operate. Phone first, in a kitchen; desk second.

Audience and job: the owner, cooking from recipes Muse extracted from saved reels; at a desk, reviewing what the importer held back. Constraints: existing FastAPI endpoints only; many quantities, servings and times are missing; no images exist; no Instagram branding or colours; fake data only in demos.

Memorable moment: cook mode, where each step is one big glazed tile and a row of small tiles along the top glazes in as you go.

## Direction contract

THESIS: The recipe as a glazed tile backsplash you read from across the kitchen: every fact sits on a tile, and a fact Muse never gave is an empty, unglazed tile instead of a blank or a guess. Refuses the photo-card food feed and the cream food-magazine page.

OWN-WORLD: Cool white glazed tile ground with 1px grout lines; cobalt glaze is the committed shell colour (header band, primary action, the whole cook-mode field). Pale cobalt tile chips hold amounts; jade glaze confirms, tomato glaze rejects. Missing facts are dashed, unglazed tiles reading "not stated". Archivo variable throughout: condensed bold for titles, amounts and step numbers like enamel tile lettering, normal width for reading. Corners 3px, a faint glaze highlight on tiles, no shadows on content.

STORY: Find a recipe by name or ingredient, see at a glance what it states and what it doesn't, start cooking, follow one step at a time with that step's ingredients in front of you, and open the reel when something looks off. At a desk, approve or reject held-back recipes against their reels.

FIRST VIEWPORT: Phone, 390 wide. Cobalt band: "Reel Recipes" in condensed bold white, Review link with its count, and the search field on the band. Below on the tile ground, the recipe list in whole tiles: condensed title, creator, ingredient count, tags. Recipe view: title, a row of three fact tiles (serves, prep, cook; empty tiles where unstated), a full-width cobalt "Start cooking" button in reach of the thumb, "Open the reel" beside it, then ingredients with amount chips in a fixed column.

FORM: Glazed kitchen tile wall with enamel tile lettering; position 6 of the ordered list; seed:f4e10b923838110e. Signature move: the backsplash progress row in cook mode (hollow tile pending, glazed tile done, reversed tile current; tap a tile to jump). Raises: from the variable-font specimen, scale alone carries rank in cook mode (the step at display size, everything else small); from the centre-rail setting, states are marks in a fixed cell (hollow, filled, reversed, struck) used the same way on every screen; from the character catalog, lists reflow in whole tiles, never broken cells; from the cassette j-card, times and counts right-aligned in a fixed column so they scan as a run.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
