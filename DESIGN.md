---
name: Reel Recipes
description: A personal recipe collection from saved reels, warm and readable on a phone at the stove.
source: UI UX Pro Max library (recipe & cooking app row; Soft UI Evolution style; recipe palette; Restaurant Menu pairing)
colors:
  primary: "#9a3412"
  primary-hover: "#7c2d12"
  primary-wash: "#fcebdc"
  secondary: "#c2410c"
  bg: "#fffbeb"
  card: "#ffffff"
  muted: "#f8f2f0"
  border: "#f0e2da"
  border-strong: "#d9c3b8"
  fg: "#0f172a"
  fg-muted: "#475569"
  approve: "#047857"
  approve-wash: "#e3f5ec"
  destructive: "#dc2626"
  destructive-wash: "#fdecea"
typography:
  display: "Playfair Display Variable, weight 650, line-height 1.12"
  body: "Karla Variable, 1.0625rem / 1.55"
radius: { sm: 8px, md: 12px, lg: 16px, pill: 999px }
---

# Reel Recipes design system

Tokens live in `frontend/src/styles/base.css` (`:root`); each screen has its own stylesheet beside it.

## Where it comes from

Picked with the UI UX Pro Max library. Its "Recipe & Cooking App" row recommends warm food tones (terracotta, sage, cream) and soft, rounded styles. Of those, **Soft UI Evolution** was chosen over the primary Claymorphism, which the library aims at children's apps. The palette is the library's recipe palette. Its green accent (#059669) is deepened to #047857 so white text on the Approve button passes 4.5:1. The type is the library's culinary pairing ("Restaurant Menu"): Playfair Display for headings, Karla for text, with Playfair used in its regular case rather than small caps because long dish names need the width.

## Principles

- **Warm and quiet.** Cream ground, white cards, terracotta only where something can be done or where you are (buttons, links, the current tab, the current cook step).
- **Soft depth, not borders.** Cards lift on soft warm shadows (`--shadow-sm`, `--shadow`, `--shadow-lift` on hover); dividers inside cards are 1px `--border`.
- **Missing is visible.** Anything Muse didn't state is a dashed, empty card or chip saying "Not stated": the outline only, no white fill or shadow, so it never reads as a value. An amount stays a blank cell, with no dashed frame, only when a note like "to taste" or "garnish" explains it, so a real gap always stands out. Times keep each number with its unit ("1 hr" / "45 min", never "45" / "min").
- **Readable at arm's length.** Body 17px, cook steps up to 38px, 44px+ touch targets, Back/Next in a sticky bottom bar.
- **Decisions have their own colours.** Green only for Approve or an approved reason, red only for Reject, a rejected reason and errors.

## Components

- **Header:** sticky cream bar, brand in Playfair terracotta, nav as a pill segmented control (the current item is a white pill with a soft shadow); the review count is a small terracotta-wash pill.
- **Search:** white rounded field with a soft shadow; focus turns the border terracotta with a 4px wash ring.
- **Recipe card:** white, 12px corners, soft shadow, lifts 2px on hover; dish name in Playfair, byline, an ingredient-count pill in words ("7 ingredients"), then the tags as one small muted line of text ("Noodles, Vegetarian"). Never tag pills: a pill reads as tappable, and search doesn't cover tags.
- **Fact cards:** servings, prep, cook; value in Karla bold, scaled to the card so words never split.
- **Demo note (public demo only):** one centred line in terracotta on the terracotta wash above the band, scrolling away with the page: "A demo with invented recipes. Try anything: it resets every day. Source on GitHub".
- **Same-reel line:** under the recipe buttons, one sentence: "Also in this reel:" in body text, then the other dish names as bold terracotta links, each padded to a 44px+ tap height. A line, not cards or buttons, so it stays below Start cooking in weight.
- **Same-reel line in cook mode:** the same sentence, under the step's ingredients, only on a step that uses that recipe ("brush with the gochujang glaze"). The recipe page lists every sibling; cook mode shows only the one you need now.
- **Ingredient list:** amounts in a fixed column of terracotta-wash chips, item and note beside them.
- **Steps:** terracotta numbered circles.
- **Buttons:** primary terracotta, secondary white outlined, approve green, reject red outline that fills on hover; 12px corners, 200ms transitions, slight press scale.
- **Cook mode:** cream full screen, title in Playfair terracotta, numbered round step markers that wrap onto a second row on long recipes (outlined to do, terracotta wash when done, filled terracotta for the current step), the step in large Karla, the step's ingredients on white cards (one line each on phones, so they stay above the bar; their notes wait in "All ingredients", except one like "to taste" that explains a blank amount); "All ingredients" docked with Back/Next so it is always in reach; the finished screen centres one Playfair line ("All 5 steps done. Enjoy it.") in terracotta with Open the reel under it, and stacks Start again over Back to recipe in the bar.
- **Review:** each held-back recipe on a large card; the reason again in a few words ("Held back: 4 of 6 amounts missing", label bold, the rest muted) heads the actions, then "Check it against the reel", then the decision as its own group (Approve and Reject split a row in equal halves on phones; on the decided tabs the remaining decision and Move back each take a row); a decided recipe turns into a tinted row with Undo in its place; the reason in a dashed muted box until decided, then green or red wash; what the reason is about says "Check this" (a terracotta-wash pill beside the Ingredients or Steps heading, or a fact tile in the wash with a terracotta edge, shortened to "Check" in a tile too narrow for both words); status tabs as a pill segmented control.
- **App icon** (`frontend/public/icon.svg`, PNGs at 180, 192 and 512): a cream steaming bowl (three wavy steam lines, round bowl with a foot) on full-bleed terracotta `#9a3412`, the shapes kept inside the central circle so Android's mask and iOS's rounding never clip them. Flat, two colours, no camera or reel motif. Home-screen name "Recipes".

## Accessibility floor

Text contrast 4.5:1 or better (terracotta on cream about 7.1:1, white on terracotta about 7.3:1, white on approve green about 5.5:1); visible 3px focus rings; reduced motion turns off transitions and the step slide.
