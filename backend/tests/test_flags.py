import pytest

from app.importer.flags import FLAG_DESCRIPTIONS, REVIEW_FLAGS, classify, compute_flags, is_unquantified
from app.importer.schema import Ingredient, Recipe
from tests.conftest import recipe


def flags_for(**overrides):
    return compute_flags(Recipe.model_validate(recipe(**overrides)))


def classified(**overrides):
    return classify(Recipe.model_validate(recipe(**overrides)))


def test_complete_recipe_is_ok_with_no_flags():
    c = classified()
    assert (c.status, c.flags, c.review_reason) == ("ok", [], None)


def test_every_flag_has_a_description():
    assert set(REVIEW_FLAGS) <= set(FLAG_DESCRIPTIONS)


@pytest.mark.parametrize("overrides, flag", [
    ({"ingredients": None}, "no_ingredients"),
    ({"ingredients": []}, "no_ingredients"),
    ({"ingredients": "rice, water"}, "no_ingredients"),
    ({"steps": None}, "no_steps"),
    ({"steps": ["", "  "]}, "no_steps"),
    ({"servings": "a crowd"}, "servings_unparsed"),
    ({"prep_minutes": "about 10"}, "prep_minutes_unparsed"),
    ({"cook_minutes": "overnight"}, "cook_minutes_unparsed"),
])
def test_review_flags_send_the_recipe_to_review(overrides, flag):
    c = classified(**overrides)
    assert flag in c.flags
    assert c.status == "needs_review"
    assert FLAG_DESCRIPTIONS[flag] in c.review_reason


def test_review_reason_lists_every_blocking_problem():
    c = classified(ingredients=None, steps=None)
    assert c.review_reason == "no ingredients; no steps"


@pytest.mark.parametrize("ingredient, expected", [
    ({"item": "salt"}, True),
    # Excused: to taste, optional, to serve / for serving, garnish.
    ({"item": "salt", "notes": "to taste"}, False),
    ({"item": "salt", "notes": "Salt To Taste"}, False),
    ({"item": "jalapeño", "notes": "or crushed red pepper to taste"}, False),
    ({"item": "chili flakes", "notes": "optional"}, False),
    ({"item": "jasmine rice", "notes": "hot steaming, to serve"}, False),
    ({"item": "balsamic", "notes": "optional, for serving"}, False),
    ({"item": "parsley", "notes": "for garnish"}, False),
    ({"item": "cilantro", "notes": "to garnish, shown in video"}, False),
    ({"item": "chives", "notes": "garnish"}, False),
    # Any other note is not an excuse.
    ({"item": "flour", "notes": "for coating"}, True),
    ({"item": "oil", "notes": "for frying"}, True),
    ({"item": "olive oil", "notes": "extra virgin, to finish"}, True),
    ({"item": "nectarines", "notes": "or peach or mango"}, True),
    ({"item": "mayonnaise", "notes": "shown in video"}, True),
    ({"item": "flour", "notes": "sifted"}, True),
    ({"item": "oil", "notes": "as needed"}, True),
    # A unit alone doesn't excuse a missing quantity.
    ({"item": "salt", "unit": "pinch"}, True),
    ({"item": "salt", "unit": "to taste"}, True),
    ({"item": "salt", "quantity": "a pinch"}, False),
    ({"item": "eggs", "quantity": 2}, False),
])
def test_what_counts_as_unquantified(ingredient, expected):
    assert is_unquantified(Ingredient.model_validate(ingredient)) is expected


def test_to_taste_ingredients_do_not_send_a_recipe_to_review():
    ingredients = [{"item": "salt", "notes": "to taste"}, {"item": "pepper", "notes": "to taste"}, {"item": "rice", "quantity": 1}]
    assert classified(ingredients=ingredients).status == "ok"


def test_half_unquantified_is_not_most():
    ingredients = [{"item": "a"}, {"item": "b"}, {"item": "c", "quantity": 1}, {"item": "d", "quantity": 1}]
    assert "most_ingredients_unquantified" not in flags_for(ingredients=ingredients)


def test_more_than_half_unquantified_goes_to_review():
    ingredients = [{"item": "a"}, {"item": "b"}, {"item": "c"}, {"item": "d", "quantity": 1}]
    c = classified(ingredients=ingredients)
    assert "most_ingredients_unquantified" in c.flags and c.status == "needs_review"


@pytest.mark.parametrize("overrides, flag", [
    ({"title": None}, "no_title"),
    ({"ingredients": [{"item": None, "quantity": 1}, {"item": "rice", "quantity": 1}]}, "ingredient_missing_item"),
    ({"ingredients": [{"item": "rice", "quantity": 1}, "2 cups water"]}, "ingredients_unreadable"),
    ({"steps": ["Boil.", 3]}, "steps_unreadable"),
    ({"tags": "quick, easy"}, "tags_unreadable"),
    ({"ingredients": [{"item": "salt", "quantity": "a pinch"}]}, "quantity_not_numeric"),
    ({"ingredients": [{"item": "butter", "quantity": 1, "unit": "knob"}]}, "unit_not_recognized"),
])
def test_information_flags_do_not_hold_a_recipe_back(overrides, flag):
    c = classified(**overrides)
    assert flag in c.flags
    assert c.status == "ok"
