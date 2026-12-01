"""Per-recipe flags: what is missing or questionable in a record, and whether it needs review.

A recipe goes to review only when it has no ingredients, no steps, most of its ingredients have
no quantity and no note excusing it ("to taste", "optional", "to serve", "garnish"), or its servings or times can't be read. Other
flags are recorded for information and don't hold the recipe back.
"""

import re
from dataclasses import dataclass

from app.importer.schema import Ingredient, Recipe

FLAG_DESCRIPTIONS = {
    # Send the recipe to review.
    "no_ingredients": "no ingredients",
    "no_steps": "no steps",
    "most_ingredients_unquantified": "most ingredients have no quantity and no note excusing it (to taste, optional, to serve, garnish)",
    "servings_unparsed": "servings couldn't be read as a number or range",
    "prep_minutes_unparsed": "prep time couldn't be read as minutes",
    "cook_minutes_unparsed": "cook time couldn't be read as minutes",
    # For information only.
    "no_title": "title is empty",
    "ingredient_missing_item": "an ingredient has no item name",
    "ingredients_unreadable": "some ingredients aren't {item, quantity, unit, notes} objects, so they were left out",
    "steps_unreadable": "steps isn't a list of text, or some steps aren't text, so they were left out",
    "tags_unreadable": "tags isn't a list of text, or some tags aren't text, so they were left out",
    "quantity_not_numeric": "some quantities have no numeric value (their text is kept)",
    "unit_not_recognized": "some units aren't in the unit table (their text is kept)",
}

REVIEW_FLAGS = (
    "no_ingredients",
    "no_steps",
    "most_ingredients_unquantified",
    "servings_unparsed",
    "prep_minutes_unparsed",
    "cook_minutes_unparsed",
)

# The only notes that excuse a missing quantity: "to taste", "optional", "to serve" / "for serving",
# and garnish in any form ("to garnish", "for garnish", "garnishing"). Any other note ("for coating",
# "shown in video", "or peach or mango") does not, and neither does a unit.
_EXCUSES_MISSING_QUANTITY = re.compile(r"\b(?:to taste|optional|to serve|for serving|garnish\w*)\b", re.IGNORECASE)


def is_unquantified(ingredient: Ingredient) -> bool:
    """No quantity, and no note excusing it."""
    if ingredient.quantity.text is not None:
        return False
    return not _EXCUSES_MISSING_QUANTITY.search(ingredient.notes or "")


def compute_flags(recipe: Recipe) -> list[str]:
    flags = []
    if not recipe.ingredients:
        flags.append("no_ingredients")
    if not recipe.steps:
        flags.append("no_steps")
    unquantified = sum(is_unquantified(i) for i in recipe.ingredients)
    if recipe.ingredients and unquantified * 2 > len(recipe.ingredients):
        flags.append("most_ingredients_unquantified")
    for name in ("servings", "prep_minutes", "cook_minutes"):
        if getattr(recipe, name).unparsed:
            flags.append(f"{name}_unparsed")
    if not recipe.title:
        flags.append("no_title")
    if any(not i.item for i in recipe.ingredients):
        flags.append("ingredient_missing_item")
    for name in recipe.unreadable:
        flags.append(f"{name}_unreadable")
    if any(i.quantity.unparsed for i in recipe.ingredients):
        flags.append("quantity_not_numeric")
    if any(i.unit and not i.unit_normalized for i in recipe.ingredients):
        flags.append("unit_not_recognized")
    return flags


@dataclass
class Classification:
    status: str  # "ok" | "needs_review"
    flags: list[str]
    review_reason: str | None


def classify(recipe: Recipe) -> Classification:
    flags = compute_flags(recipe)
    blocking = [f for f in REVIEW_FLAGS if f in flags]
    if blocking:
        return Classification("needs_review", flags, "; ".join(FLAG_DESCRIPTIONS[f] for f in blocking))
    return Classification("ok", flags, None)
