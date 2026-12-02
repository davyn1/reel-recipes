"""Score Muse's extraction of one recipe against the same recipe checked by hand against its reel.

Both sides go through the importer's schema, so units, quantities and times are read the same way
and only what Muse got right or wrong is measured, not how the importer reads it.

Every compared value gets one verdict:
    correct   Muse and the verified recipe agree
    wrong     both have a value, and they differ
    missed    the verified recipe has it, Muse left it out
    invented  Muse has it, the verified recipe doesn't
Values neither side knows (a "to taste" salt with no quantity on both) aren't scored.

What's compared:
    ingredients  paired on the normalized item name, so the verified file keeps Muse's name when
                 it means the right ingredient ("Spring onion", not "scallions"). An ingredient
                 can appear twice; each copy pairs once.
    quantities   on paired ingredients: the parsed min/max ("1 1/2" equals 1.5), or the text when
                 neither side parses
    units        on paired ingredients: the normalized unit ("tbs" equals "tablespoon")
    steps        in order: a verified step is found when a later Muse step reads nearly the same
                 (STEP_SIMILARITY) and has the same numbers. Nearly the same text with different
                 numbers ("bake 20 min" for "bake 25 min") is wrong.
    servings, prep_minutes, cook_minutes: parsed values, as for quantities
Notes, title, creator and tags aren't scored.
"""

import re
from collections import Counter
from dataclasses import dataclass, field
from difflib import SequenceMatcher

from app.importer.schema import Amount, Ingredient, Recipe, normalize_text

CORRECT, WRONG, MISSED, INVENTED = "correct", "wrong", "missed", "invented"
VERDICTS = (CORRECT, WRONG, MISSED, INVENTED)
CATEGORIES = ("ingredients", "quantities", "units", "steps", "servings and times")
FIELDS = ("servings", "prep_minutes", "cook_minutes")
STEP_SIMILARITY = 0.8


def verdict(muse_known: bool, truth_known: bool, equal: bool) -> str | None:
    if not muse_known and not truth_known:
        return None
    if not muse_known:
        return MISSED
    if not truth_known:
        return INVENTED
    return CORRECT if equal else WRONG


def same_amount(a: Amount, b: Amount) -> bool:
    if a.min is not None or b.min is not None:
        return (a.min, a.max) == (b.min, b.max)
    return normalize_text(a.text) == normalize_text(b.text)


def amount_verdict(muse: Amount, truth: Amount) -> str | None:
    return verdict(muse.text is not None, truth.text is not None, same_amount(muse, truth))


def unit_key(ingredient: Ingredient) -> str | None:
    return ingredient.unit_normalized or normalize_text(ingredient.unit) or None


def numbers(text: str) -> list[str]:
    return re.findall(r"\d+(?:[.,/]\d+)?", text)


@dataclass
class IngredientResult:
    truth: Ingredient | None  # None: Muse invented it
    muse: Ingredient | None  # None: Muse missed it
    quantity: str | None = None
    unit: str | None = None


@dataclass
class StepResult:
    truth: str | None  # None: an extra step Muse added
    muse: str | None  # None: Muse missed it
    verdict: str


@dataclass
class RecipeScore:
    title: str | None
    reel_url: str
    source: str | None  # Muse's "caption" or "mixed"
    ingredients: list[IngredientResult] = field(default_factory=list)
    steps: list[StepResult] = field(default_factory=list)
    fields: dict[str, tuple[str, Amount, Amount]] = field(default_factory=dict)  # name: (verdict, muse, truth)

    def tally(self) -> dict[str, Counter]:
        counts = {c: Counter() for c in CATEGORIES}
        for r in self.ingredients:
            counts["ingredients"][CORRECT if r.muse and r.truth else MISSED if r.truth else INVENTED] += 1
            if r.quantity:
                counts["quantities"][r.quantity] += 1
            if r.unit:
                counts["units"][r.unit] += 1
        for s in self.steps:
            counts["steps"][s.verdict] += 1
        for v, _, _ in self.fields.values():
            counts["servings and times"][v] += 1
        return counts


def pair_ingredients(muse: list[Ingredient], truth: list[Ingredient]) -> list[IngredientResult]:
    """Verified order first, each paired with the first unpaired Muse ingredient of the same name;
    then Muse's leftovers, which it invented."""
    left = list(range(len(muse)))
    results = []
    for t in truth:
        j = next((j for j in left if t.item_normalized and muse[j].item_normalized == t.item_normalized), None)
        if j is None:
            results.append(IngredientResult(truth=t, muse=None))
            continue
        left.remove(j)
        m = muse[j]
        results.append(
            IngredientResult(
                truth=t,
                muse=m,
                quantity=amount_verdict(m.quantity, t.quantity),
                unit=verdict(unit_key(m) is not None, unit_key(t) is not None, unit_key(m) == unit_key(t)),
            )
        )
    results += [IngredientResult(truth=None, muse=muse[j]) for j in left]
    return results


def similar(a: str, b: str) -> bool:
    return SequenceMatcher(None, normalize_text(a), normalize_text(b)).ratio() >= STEP_SIMILARITY


def pair_steps(muse: list[str], truth: list[str]) -> list[StepResult]:
    """Each verified step looks for a similar Muse step after the last one found."""
    results = []
    used = set()
    start = 0
    for t in truth:
        j = next((j for j in range(start, len(muse)) if similar(muse[j], t)), None)
        if j is None:
            results.append(StepResult(truth=t, muse=None, verdict=MISSED))
            continue
        used.add(j)
        start = j + 1
        results.append(StepResult(truth=t, muse=muse[j], verdict=CORRECT if numbers(muse[j]) == numbers(t) else WRONG))
    results += [StepResult(truth=None, muse=m, verdict=INVENTED) for j, m in enumerate(muse) if j not in used]
    return results


def score_recipe(muse: Recipe, truth: Recipe) -> RecipeScore:
    score = RecipeScore(title=truth.title or muse.title, reel_url=truth.reel_url, source=muse.source)
    score.ingredients = pair_ingredients(muse.ingredients, truth.ingredients)
    score.steps = pair_steps(muse.steps, truth.steps)
    for name in FIELDS:
        m, t = getattr(muse, name), getattr(truth, name)
        v = amount_verdict(m, t)
        if v:
            score.fields[name] = (v, m, t)
    return score


def total(scores: list[RecipeScore]) -> dict[str, Counter]:
    counts = {c: Counter() for c in CATEGORIES}
    for s in scores:
        for category, c in s.tally().items():
            counts[category].update(c)
    return counts


def accuracy(counts: Counter) -> float | None:
    """Share of scored values Muse got right; None when nothing was scored."""
    n = sum(counts[v] for v in VERDICTS)
    return counts[CORRECT] / n if n else None
