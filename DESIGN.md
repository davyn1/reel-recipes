---
name: Reel Recipes
description: Recipes from saved reels, set out as a glazed tile wall you can read from across the kitchen.
colors:
  cobalt: "#1d3c9e"
  cobalt-deep: "#142d7a"
  cobalt-ink: "#1a3487"
  cobalt-wash: "#e3e9fb"
  cobalt-line: "#7d93d6"
  on-cobalt-muted: "#c9d4f6"
  ground: "#eef1f5"
  tile: "#ffffff"
  grout: "#d6dce4"
  grout-strong: "#a9b3c1"
  ink: "#141a24"
  ink-muted: "#4f5a6a"
  jade: "#1c7356"
  jade-deep: "#155a43"
  jade-wash: "#def1e9"
  tomato: "#b3361f"
  tomato-deep: "#8f2a17"
  tomato-wash: "#fbe5df"
typography:
  display:
    fontFamily: "Archivo Variable, system-ui, sans-serif"
    fontSize: "clamp(1.625rem, 1.2rem + 2vw, 2.5rem)"
    fontWeight: 560
    lineHeight: 1.28
    letterSpacing: "-0.005em"
  headline:
    fontFamily: "Archivo Variable, system-ui, sans-serif"
    fontSize: "2.75rem"
    fontWeight: 750
    lineHeight: 1.05
    letterSpacing: "-0.005em"
    fontVariation: "'wdth' 72"
  title:
    fontFamily: "Archivo Variable, system-ui, sans-serif"
    fontSize: "1.5rem"
    fontWeight: 750
    lineHeight: 1.05
    letterSpacing: "-0.005em"
    fontVariation: "'wdth' 72"
  numeral:
    fontFamily: "Archivo Variable, system-ui, sans-serif"
    fontSize: "1.5rem"
    fontWeight: 800
    lineHeight: 1.05
    fontFeature: "'tnum' 1"
    fontVariation: "'wdth' 72"
  amount:
    fontFamily: "Archivo Variable, system-ui, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 750
    lineHeight: 1.2
    fontFeature: "'tnum' 1"
    fontVariation: "'wdth' 85"
  body:
    fontFamily: "Archivo Variable, system-ui, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 400
    lineHeight: 1.5
  label:
    fontFamily: "Archivo Variable, system-ui, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 600
    lineHeight: 1.3
rounded:
  tile: "3px"
spacing:
  grout-gap: "4px"
  xs: "0.5rem"
  sm: "0.75rem"
  md: "1.25rem"
  lg: "1.5rem"
  gutter: "clamp(1rem, 4vw, 2rem)"
  tile-grid: "56px"
components:
  button-primary:
    backgroundColor: "{colors.cobalt}"
    textColor: "{colors.tile}"
    rounded: "{rounded.tile}"
    padding: "0 1.25rem"
    height: "3rem"
  button-primary-hover:
    backgroundColor: "{colors.cobalt-deep}"
    textColor: "{colors.tile}"
  button-secondary:
    backgroundColor: "{colors.tile}"
    textColor: "{colors.ink}"
    rounded: "{rounded.tile}"
    padding: "0 1.25rem"
    height: "3rem"
  button-secondary-hover:
    backgroundColor: "{colors.tile}"
    textColor: "{colors.cobalt-ink}"
  button-approve:
    backgroundColor: "{colors.jade}"
    textColor: "{colors.tile}"
    rounded: "{rounded.tile}"
    padding: "0 1.25rem"
    height: "3rem"
  button-approve-hover:
    backgroundColor: "{colors.jade-deep}"
    textColor: "{colors.tile}"
  button-reject:
    backgroundColor: "{colors.tile}"
    textColor: "{colors.tomato}"
    rounded: "{rounded.tile}"
    padding: "0 1.25rem"
    height: "3rem"
  button-reject-hover:
    backgroundColor: "{colors.tomato}"
    textColor: "{colors.tile}"
  search-input:
    backgroundColor: "{colors.tile}"
    textColor: "{colors.ink}"
    rounded: "{rounded.tile}"
    padding: "0 1rem 0 2.9rem"
    height: "3.25rem"
  recipe-tile:
    backgroundColor: "{colors.tile}"
    textColor: "{colors.ink}"
    padding: "1rem 1rem 1.1rem"
  fact-tile:
    backgroundColor: "{colors.tile}"
    textColor: "{colors.ink}"
    typography: "{typography.numeral}"
    rounded: "{rounded.tile}"
    padding: "0.55rem 0.7rem"
    height: "4.5rem"
  amount-chip:
    backgroundColor: "{colors.cobalt-wash}"
    textColor: "{colors.cobalt-ink}"
    typography: "{typography.amount}"
    rounded: "{rounded.tile}"
    padding: "0.3rem 0.45rem"
    width: "6.5rem"
  count-chip:
    backgroundColor: "{colors.tile}"
    textColor: "{colors.cobalt-ink}"
    rounded: "{rounded.tile}"
    padding: "0 0.35rem"
    height: "1.5rem"
  step-number:
    backgroundColor: "{colors.cobalt}"
    textColor: "{colors.tile}"
    rounded: "{rounded.tile}"
    size: "2.25rem"
  step-tile-current:
    backgroundColor: "{colors.tile}"
    textColor: "{colors.cobalt-ink}"
    rounded: "{rounded.tile}"
    size: "2.75rem"
  cook-next:
    backgroundColor: "{colors.tile}"
    textColor: "{colors.cobalt-ink}"
    rounded: "{rounded.tile}"
    padding: "0 1rem"
    height: "4rem"
  cook-next-hover:
    backgroundColor: "{colors.cobalt-wash}"
    textColor: "{colors.cobalt-ink}"
  status-tab-current:
    backgroundColor: "{colors.cobalt}"
    textColor: "{colors.tile}"
    rounded: "{rounded.tile}"
    padding: "0 1rem"
    height: "2.75rem"
---

# Design System: Reel Recipes

## Overview

**Creative North Star: "The Glazed Backsplash"**

The recipe is a kitchen tile wall read from arm's length. A cool white ground is ruled by 1px grout lines on a 56px grid; every fact sits on a white glazed tile; cobalt glaze is the committed shell colour, carrying the header band, the primary action and the entire cook-mode field. Lettering behaves like enamel tile lettering: Archivo condensed and heavy for titles, numbers and step marks, normal width for anything you read as a sentence.

Honesty about gaps is a visual rule, not just copy. A value the extraction never gave (a serving count, a time, an amount) is an empty, unglazed tile: dashed grout-coloured border, no fill, "not stated" in small muted text. It is never left blank and never filled with a guess. States are marks in a fixed cell used the same way on every screen: hollow is to-do or unknown, glazed is done or stated, reversed (white on cobalt or cobalt on white) is current, dashed is missing.

The system is dense but calm: a quiet tool, not a magazine. There are no photographs, no drop shadows on content and no decorative colour beyond cobalt, jade and tomato. It deliberately rejects the photo-card food feed and the cream food-magazine page.

**Key Characteristics:**
- Grouted tile ground (1px grout lines on a 56px grid) behind every screen except cook mode.
- Cobalt glaze for the shell band, primary action and the whole cook-mode field.
- White tiles with a faint inset glaze highlight; 3px corners everywhere.
- Dashed, unglazed tiles for anything not stated.
- Archivo variable, width axis at 72% for titles and numbers, 100% for reading.
- Jade approves, tomato rejects; nothing else carries semantic colour.
- Line icons from one family (lucide), stroke 2.25 to 3, always beside a text label or an accessible name.

## Colors

Cool porcelain neutrals with one committed glaze (cobalt) and two decision glazes (jade, tomato), each with a deep hover tone and a pale wash.

### Primary
- **Cobalt Glaze** (cobalt): the shell band, primary buttons, step numbers, the current status tab, links, focus rings, selection, and the full cook-mode background. Also the browser theme colour.
- **Fired Cobalt** (cobalt-deep): hover on cobalt buttons and links; the 1px inset line at the foot of the band.
- **Cobalt Lettering** (cobalt-ink): text set on pale cobalt or white-on-cobalt tiles: amounts, counts, the current step tile, the cook "Next" button label.
- **Cobalt Wash** (cobalt-wash): the pale glaze of amount chips and ingredient-count tiles; hover on the white cook "Next" button; inline code.
- **Cobalt Rule** (cobalt-line): the search field border when focused on the band.
- **Glaze Mist** (on-cobalt-muted): secondary text on cobalt (cook-mode notes, "screen stays on", pending step numbers, empty tiles on cobalt).

### Secondary
- **Jade Glaze** (jade, jade-deep, jade-wash): approval only. Solid jade for the Approve button (deep on hover); jade wash with jade-deep text for an approved reason tile and success notes.

### Tertiary
- **Tomato Glaze** (tomato, tomato-deep, tomato-wash): rejection and errors only. The Reject button is a tomato outline that floods solid tomato on hover; tomato wash with tomato-deep text for a rejected reason tile and error notes; plain tomato for inline error text.

### Neutral
- **Porcelain Ground** (ground): the wall behind everything; carries the grout grid.
- **White Tile** (tile): every content surface: recipe tiles, fact tiles, panels, notices, the search field, secondary buttons.
- **Grout** (grout): the 1px grid lines, tile and panel borders, list dividers, tag outlines.
- **Dark Grout** (grout-strong): the dashed border of empty tiles, secondary button and status-tab outlines, the scrollbar thumb.
- **Ink** (ink): body text and titles.
- **Muted Ink** (ink-muted): bylines, labels, notes, result counts, "not stated".

### Named Rules
**The One Glaze Rule.** Cobalt is the only brand colour. Jade and tomato appear only where a review decision or an error is being shown; never as decoration, tags or categories.

**The Unglazed Tile Rule.** A missing fact is a dashed grout-strong border on a transparent tile with "not stated" in muted label type. It never collapses, never shows a dash or zero, and never borrows a fill colour.

## Typography

**Display Font:** Archivo Variable (with system-ui, sans-serif)
**Body Font:** Archivo Variable, same family
**Label/Mono Font:** Archivo for labels; a system monospace stack (ui-monospace, Cascadia Mono, Consolas) only for inline code

**Character:** One variable family stretched two ways. Narrow and heavy (width 72%, weights 750 to 800) reads like enamel tile lettering for names and numbers; normal width at 400 to 650 carries every sentence.

### Hierarchy
- **Display** (560, clamp(1.625rem to 2.5rem), 1.28, normal width): the current step in cook mode, max 34ch. The only display-size text in the system, and it is deliberately not condensed.
- **Headline** (750, 2.75rem stepping to 2rem under 52rem viewport, 1.05, width 72%): page titles: recipe name, review queue heading.
- **Title** (750, 1.5rem, 1.05, width 72%): recipe tile names, panel headings (2rem), review item names (2rem), the brand mark (800, 1.5rem).
- **Numeral** (800, 1.5rem, tabular, width 72%): fact-tile values, ingredient counts, step numbers (1.25rem) and cook step tiles (1.0625rem, 750). In a fact tile the value shrinks with the tile (container units) so a value keeps its words whole.
- **Amount** (750, 1.0625rem, tabular, width 85%, right-aligned): ingredient amounts on their chips. Centred and 1.25rem on the white chips in cook mode.
- **Body** (400, 1.0625rem, 1.5; steps at 1.55): reading text, max measure 66ch. Ingredient names at 650.
- **Label** (600, 0.875rem): fact-tile captions, bylines, notes, toggles, "not stated". Tags at 550, 0.8125rem.

Type steps: 0.875, 1.0625, 1.25, 1.5, 2, 2.75rem.

### Named Rules
**The Enamel Lettering Rule.** Width 72% is for names and numbers only: titles, counts, fact values, step numbers. Sentences, labels and the cook-mode step text stay at normal width.

**The Scale Carries Rank Rule.** In cook mode the step text is the only large element; everything else (recipe title, ingredients, controls) is set small or at body size. Rank comes from size, not from extra labels above the step.

## Layout

Single column, phone first, centred in a 64rem container (52rem in cook mode) with a fluid side gutter (clamp(1rem, 4vw, 2rem)). The cobalt band spans the full width; its contents share the container.

Recipe lists reflow in whole tiles: an auto-fill grid with a 17rem minimum column, neighbouring tiles overlapping by 1px so they share a single grout line. A tile is never split or truncated across a row.

The recipe view stacks title, three equal fact tiles (serves, prep, cook; max 30rem wide), then the action row (full-width buttons under 30rem viewport), then a two-column body from 52rem up: ingredients panel (18 to 25rem) beside steps. Ingredients put amounts in a fixed 6.5rem column so the eye runs straight down them; steps put the number tile in a fixed 2.25rem column.

The review queue uses the same two-column split (16 to 24rem plus the rest), collapsing under 52rem, with decision buttons together at the foot of each item, separated by a grout rule.

Cook mode is a full-height cobalt column: title and close at the top, the backsplash row of step tiles beneath, the step at display size, and Back / Next held in a sticky footer in the thumb zone (Back 1 part, Next 2 parts, 4rem tall).

Breakpoints: 52rem (two columns collapse) and 30rem (action buttons go full width, panels tighten to 1rem padding). Recurring spacing: 4px between tiles in a tile row, then 0.5, 0.75, 1.25 and 1.5rem.

## Elevation & Depth

Flat. Depth comes from tone (white tile on porcelain ground, cobalt field) and from grout lines, not from cast shadows. The one depth device is the glaze: a faint inset highlight along the top edge and an even fainter inset shade along the bottom, on glazed tiles and filled buttons only.

### Shadow Vocabulary
- **Glaze** (`box-shadow: inset 0 1px 0 rgb(255 255 255 / 0.6), inset 0 -1px 0 rgb(20 26 36 / 0.06)`): recipe tiles, fact tiles, the search field, filled buttons, the current nav item, the current step tile, step numbers. Removed from empty tiles.
- **Band seam** (`box-shadow: inset 0 -1px 0` cobalt-deep): the bottom edge of the cobalt band.
- **Footer rule** (`box-shadow: 0 -1px 0` at 35% white): the top edge of the sticky cook controls; a hairline, not a lift.

### Named Rules
**The Glaze, Not Shadow Rule.** Surfaces never cast drop shadows. A tile reads as glazed through the inset highlight; an unglazed (empty) tile has none.

## Shapes

Every corner is 3px: tiles, chips, buttons, fields, tabs, notices. Borders are 1px grout for tiles and panels, 2px for buttons (transparent on filled ones so all buttons share one box), 1.5px dashed for empty tiles and the undecided review reason. Recipe tiles in the list are square-cornered so shared grout lines meet cleanly. Interactive targets are at least 2.75rem; primary kitchen actions are 3.5 to 4rem tall.

## Components

### Buttons
Tactile glazed blocks; one vocabulary on every screen.
- **Shape:** gently squared (3px), 3rem tall, 2px border, weight 650 label with an optional leading line icon.
- **Primary:** cobalt with white text and the glaze; fired cobalt on hover. On the recipe view it grows to 3.5rem and 1.25rem type.
- **Secondary:** white tile with a dark-grout outline; outline and text turn cobalt on hover.
- **Approve / Reject:** solid jade (deep on hover); tomato outline on white that floods tomato with white text on hover.
- **States:** colour transitions at 150ms with an ease-out curve; 1px press-down on active; disabled at 55% opacity with a progress cursor. Focus is a 3px cobalt ring offset 2px (white ring on cobalt surfaces).

### Chips
- **Amount chip:** pale cobalt wash, cobalt lettering, right-aligned tabular numerals at width 85%, fixed 6.5rem column. White chip, centred, in cook mode.
- **Count chip:** small white tile on the band (cobalt on the current nav item) holding the review count.
- **Ingredient count:** pale cobalt tile at the right of a recipe tile, condensed numeral over a tiny label; becomes an empty tile when there are no ingredients.
- **Tags:** grout-outlined, no fill, muted 0.8125rem text; display only.

### Cards / Containers
- **Recipe tile:** white, 1px grout border shared with neighbours, glaze, square corners; the whole tile is the link. Hover tints to a barely-blue white; focus draws an inset 3px cobalt outline.
- **Fact tile:** white, grout border, 3px, glaze, 4.5rem minimum; value above caption.
- **Panel / review item / notice:** white, 1px grout border, 3px, 1.25rem padding (1rem on phones), no glaze.
- **Reason tile:** dashed grout-strong while undecided; jade wash once approved, tomato wash once rejected.

### Inputs / Fields
- **Search:** white tile on the cobalt band, 3.25rem tall, 2px white border, 1.25rem text, cobalt search icon inset at left, glaze.
- **Focus:** white 3px outline offset 2px (it sits on cobalt), border shifts to cobalt rule.
- **Checkbox toggle:** native control tinted cobalt via accent colour, 1.1rem, muted label, 2.75rem target.

### Navigation
- **Band:** full-width cobalt, brand mark in condensed white at left, links at right in pale text, weight 600, 2.75rem targets. Hover adds a 10% white wash; the current page is a reversed white tile with cobalt lettering and glaze.
- **Status tabs (review):** white tiles with dark-grout outline, 4px apart; the current tab is a glazed cobalt tile.
- **Pager:** muted page count left, secondary buttons right.

### Backsplash Progress Row (signature)
In cook mode, one 2.75rem tile per step, 4px apart, scrolling sideways when long. Pending steps are hollow (1.5px 35%-white outline, muted number); done steps are filled at 35% white with a check; the current step is reversed (white tile, cobalt number, glaze). Tapping a tile jumps to that step. Transitions run 220ms; the step text slides in from 0.75rem over 240ms. All motion is removed under reduced motion.

### Step Number Tile
In the recipe view each step leads with a 2.25rem cobalt glazed tile carrying a condensed white numeral in a fixed column.

## Do's and Don'ts

### Do:
- **Do** put every fact on a tile, and show a missing fact as a dashed, unglazed tile reading "not stated".
- **Do** use cobalt for the shell, the primary action and cook mode, and keep jade and tomato for review decisions and errors.
- **Do** set titles and numbers in Archivo at width 72% and weight 750 to 800; keep sentences at normal width.
- **Do** keep amounts, counts and times in a fixed, right-aligned column with tabular numerals.
- **Do** use the same state marks everywhere: hollow for to-do, filled for done, reversed for current, dashed for missing.
- **Do** keep 3px corners, 1px grout borders and the inset glaze as the only depth.
- **Do** keep kitchen actions at least 3.5rem tall and in thumb reach on phones.

### Don't:
- **Don't** cast drop shadows on tiles, panels or buttons; the inset glaze is the only shadow-like device.
- **Don't** add photographs, photo cards or a cream magazine-page treatment.
- **Don't** use platform branding, logos or colours from the source social network.
- **Don't** fill a missing quantity, serving count or time with a placeholder value, dash or zero.
- **Don't** add small uppercase labels above titles or the cook-mode step; size carries rank.
- **Don't** introduce a second display face or condense body text.
