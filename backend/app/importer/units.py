"""Unit names: Muse writes tbs, tbsp and tablespoons for the same thing.

normalize_unit maps a unit to one canonical name, or None when the unit isn't in the table.
The original text is always kept next to it; an unknown unit is never guessed at.
Single letters (T, t, c) are left out on purpose: T and t mean different spoons, and
which one Muse meant can't be told once case is unreliable.
"""

import re

CANONICAL_UNITS: dict[str, tuple[str, ...]] = {
    "tsp": ("tsp", "tsps", "teaspoon", "teaspoons"),
    "tbsp": ("tbsp", "tbsps", "tbs", "tbl", "tbls", "tablespoon", "tablespoons"),
    "cup": ("cup", "cups"),
    "fl oz": ("fl oz", "fl. oz", "fluid ounce", "fluid ounces"),
    "pint": ("pint", "pints", "pt", "pts"),
    "quart": ("quart", "quarts", "qt", "qts"),
    "gallon": ("gallon", "gallons", "gal"),
    "ml": ("ml", "mls", "milliliter", "milliliters", "millilitre", "millilitres"),
    "l": ("l", "liter", "liters", "litre", "litres"),
    "oz": ("oz", "ozs", "ounce", "ounces"),
    "lb": ("lb", "lbs", "pound", "pounds"),
    "g": ("g", "gr", "gram", "grams", "gramme", "grammes"),
    "kg": ("kg", "kgs", "kilo", "kilos", "kilogram", "kilograms"),
    "clove": ("clove", "cloves"),
    "pinch": ("pinch", "pinches"),
    "dash": ("dash", "dashes"),
    "can": ("can", "cans"),
    "slice": ("slice", "slices"),
    "piece": ("piece", "pieces", "pc", "pcs"),
    "stalk": ("stalk", "stalks"),
    "sprig": ("sprig", "sprigs"),
    "bunch": ("bunch", "bunches"),
    "handful": ("handful", "handfuls"),
    "stick": ("stick", "sticks"),
    "package": ("package", "packages", "pkg", "pkgs", "packet", "packets"),
}

_LOOKUP = {alias: canonical for canonical, aliases in CANONICAL_UNITS.items() for alias in aliases}


def normalize_unit(unit: str | None) -> str | None:
    if not unit:
        return None
    key = re.sub(r"\s+", " ", unit.strip().lower()).rstrip(".")
    return _LOOKUP.get(key)
