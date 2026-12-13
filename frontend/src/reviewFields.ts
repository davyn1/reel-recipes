// Which part of a review card each "held back because" reason is about, so the card can point at it.
// The phrases are the review flags' descriptions in backend/app/importer/flags.py (FLAG_DESCRIPTIONS
// for REVIEW_FLAGS), joined with "; ". A reason this list doesn't know simply marks nothing.

import type { Recipe } from "./api";
import { isExcused } from "./components/IngredientList";
import { amountText } from "./format";

export type ReviewField = "servings" | "prep" | "cook" | "ingredients" | "steps";

const PHRASES: [string, ReviewField][] = [
  ["no ingredients", "ingredients"],
  ["most ingredients have no quantity", "ingredients"],
  ["no steps", "steps"],
  ["servings couldn't be read", "servings"],
  ["prep time couldn't be read", "prep"],
  ["cook time couldn't be read", "cook"],
];

export function reviewFields(reason: string | null): Set<ReviewField> {
  const fields = new Set<ReviewField>();
  for (const part of (reason ?? "").split(";")) {
    const text = part.trim().toLowerCase();
    for (const [phrase, field] of PHRASES) {
      if (text.startsWith(phrase)) fields.add(field);
    }
  }
  return fields;
}

/** The reasons a recipe was held back, in a few words each, for the line beside Approve and
    Reject ("4 of 6 amounts missing", "no steps"). Reasons this list doesn't know are left out;
    the full reason is always at the top of the card. */
export function shortReasons(recipe: Pick<Recipe, "review_reason" | "ingredients">): string[] {
  const missing = recipe.ingredients.filter((i) => !amountText(i) && !isExcused(i)).length;
  const short: [string, string][] = [
    ["no ingredients", "no ingredients"],
    ["most ingredients have no quantity", `${missing} of ${recipe.ingredients.length} amounts missing`],
    ["no steps", "no steps"],
    ["servings couldn't be read", "servings unreadable"],
    ["prep time couldn't be read", "prep time unreadable"],
    ["cook time couldn't be read", "cook time unreadable"],
  ];
  const found: string[] = [];
  for (const part of (recipe.review_reason ?? "").split(";")) {
    const text = part.trim().toLowerCase();
    for (const [phrase, words] of short) {
      if (text.startsWith(phrase) && !found.includes(words)) found.push(words);
    }
  }
  return found;
}
