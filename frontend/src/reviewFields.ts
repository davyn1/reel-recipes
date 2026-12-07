// Which part of a review card each "held back because" reason is about, so the card can point at it.
// The phrases are the review flags' descriptions in backend/app/importer/flags.py (FLAG_DESCRIPTIONS
// for REVIEW_FLAGS), joined with "; ". A reason this list doesn't know simply marks nothing.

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
