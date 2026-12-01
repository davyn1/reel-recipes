import pytest

from app.importer.schema import Ingredient
from app.importer.units import normalize_unit


@pytest.mark.parametrize("unit, expected", [
    ("tbs", "tbsp"), ("tbsp", "tbsp"), ("Tbsp.", "tbsp"), ("tablespoon", "tbsp"), ("Tablespoons", "tbsp"),
    ("tsp", "tsp"), ("teaspoons", "tsp"),
    ("lb", "lb"), ("lbs", "lb"), ("pound", "lb"), ("Pounds", "lb"),
    ("cup", "cup"), ("cups", "cup"), (" CUPS ", "cup"),
    ("oz", "oz"), ("ounces", "oz"), ("fl oz", "fl oz"), ("fl.  oz", "fl oz"),
    ("g", "g"), ("grams", "g"), ("kg", "kg"), ("ml", "ml"), ("litres", "l"),
    ("cloves", "clove"), ("pinch", "pinch"), ("cans", "can"),
])
def test_known_units_map_to_one_name(unit, expected):
    assert normalize_unit(unit) == expected


@pytest.mark.parametrize("unit", [None, "", "T", "t", "c", "knob", "to taste", "large"])
def test_unknown_or_ambiguous_units_are_not_guessed(unit):
    assert normalize_unit(unit) is None


def test_ingredient_keeps_the_original_unit_next_to_the_normalized_one():
    i = Ingredient.model_validate({"item": "soy sauce", "quantity": "2", "unit": "tbs"})
    assert (i.unit, i.unit_normalized) == ("tbs", "tbsp")
    assert i.model_dump()["unit_normalized"] == "tbsp"


def test_unknown_unit_text_is_still_kept():
    i = Ingredient.model_validate({"item": "butter", "quantity": "1", "unit": "knob"})
    assert (i.unit, i.unit_normalized) == ("knob", None)
