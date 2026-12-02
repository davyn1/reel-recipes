"""Scoring Muse's record against a hand-verified one. Made-up recipes only."""

from app.accuracy.score import (
    CORRECT,
    INVENTED,
    MISSED,
    WRONG,
    accuracy,
    score_recipe,
    total,
)
from app.importer.schema import Recipe
from tests.conftest import recipe


def score(muse: dict, truth: dict):
    return score_recipe(Recipe.model_validate(recipe(**muse)), Recipe.model_validate(recipe(**truth)))


def ing(item, quantity=None, unit=None, notes=None):
    return {"item": item, "quantity": quantity, "unit": unit, "notes": notes}


def test_identical_records_are_all_correct():
    counts = score({}, {}).tally()
    assert counts["ingredients"] == {CORRECT: 4}
    assert counts["quantities"] == {CORRECT: 3}  # salt has no quantity on either side: not scored
    assert counts["units"] == {CORRECT: 3}
    assert counts["steps"] == {CORRECT: 3}
    assert counts["servings and times"] == {CORRECT: 3}


def test_ingredients_pair_on_the_normalized_name():
    s = score(
        {"ingredients": [ing("Garlic,", "4", "cloves"), ing("parsley")]},
        {"ingredients": [ing("garlic", "4", "cloves"), ing("lemon", "1")]},
    )
    by_name = {(r.truth.item if r.truth else None, r.muse.item if r.muse else None) for r in s.ingredients}
    assert by_name == {("garlic", "Garlic,"), ("lemon", None), (None, "parsley")}
    assert s.tally()["ingredients"] == {CORRECT: 1, MISSED: 1, INVENTED: 1}


def test_an_ingredient_listed_twice_pairs_once_per_copy():
    s = score(
        {"ingredients": [ing("soy sauce", "2", "tbsp")]},
        {"ingredients": [ing("soy sauce", "2", "tbsp"), ing("soy sauce", "1", "tsp", "for the sauce")]},
    )
    assert s.tally()["ingredients"] == {CORRECT: 1, MISSED: 1}


def test_quantities_compare_parsed_values():
    s = score(
        {"ingredients": [ing("flour", "1 1/2", "cups"), ing("sugar", "2"), ing("eggs", "3"), ing("salt"), ing("oil", "a glug")]},
        {"ingredients": [ing("flour", 1.5, "cup"), ing("sugar", "3"), ing("eggs"), ing("salt", "1", "tsp"), ing("oil", "A glug")]},
    )
    verdicts = {r.truth.item: r.quantity for r in s.ingredients}
    assert verdicts == {"flour": CORRECT, "sugar": WRONG, "eggs": INVENTED, "salt": MISSED, "oil": CORRECT}


def test_units_compare_normalized_and_both_unknown_is_not_scored():
    s = score(
        {"ingredients": [ing("butter", "2", "Tablespoons"), ing("milk", "1", "cup"), ing("lime", "1"), ing("basil", None, "bunch")]},
        {"ingredients": [ing("butter", "2", "tbs"), ing("milk", "1", "ml"), ing("lime", "1"), ing("basil", None, "Bunch")]},
    )
    verdicts = {r.truth.item: r.unit for r in s.ingredients}
    assert verdicts == {"butter": CORRECT, "milk": WRONG, "lime": None, "basil": CORRECT}


def test_steps_are_found_in_order_and_numbers_must_match():
    s = score(
        {"steps": ["Preheat the oven to 200C.", "Mix the batter well", "Bake for 20 minutes.", "Serve with a smile."]},
        {"steps": ["Preheat the oven to 200C.", "Mix the batter well.", "Bake for 25 minutes.", "Let it cool."]},
    )
    assert [(r.truth, r.verdict) for r in s.steps] == [
        ("Preheat the oven to 200C.", CORRECT),
        ("Mix the batter well.", CORRECT),
        ("Bake for 25 minutes.", WRONG),
        ("Let it cool.", MISSED),
        (None, INVENTED),
    ]
    assert s.steps[-1].muse == "Serve with a smile."


def test_steps_out_of_order_count_as_missed_and_invented():
    s = score({"steps": ["Fry the garlic in butter.", "Boil the noodles."]}, {"steps": ["Boil the noodles.", "Fry the garlic in butter."]})
    assert s.tally()["steps"] == {CORRECT: 1, MISSED: 1, INVENTED: 1}


def test_servings_and_times():
    s = score(
        {"servings": "4-6", "prep_minutes": "1 hr", "cook_minutes": None},
        {"servings": "4 to 6", "prep_minutes": 45, "cook_minutes": 20},
    )
    assert {k: v[0] for k, v in s.fields.items()} == {"servings": CORRECT, "prep_minutes": WRONG, "cook_minutes": MISSED}


def test_unknown_on_both_sides_is_left_out():
    s = score({"servings": None, "prep_minutes": None, "cook_minutes": None}, {"servings": None, "prep_minutes": None, "cook_minutes": None})
    assert s.fields == {}
    assert accuracy(s.tally()["servings and times"]) is None


def test_totals_add_up_across_recipes_and_accuracy_is_the_correct_share():
    a = score({}, {})
    b = score({"ingredients": [ing("noodles", 200, "g")]}, {})  # missed garlic, butter, salt
    counts = total([a, b])
    assert counts["ingredients"] == {CORRECT: 5, MISSED: 3}
    assert accuracy(counts["ingredients"]) == 5 / 8


def test_source_comes_from_muse():
    assert score({"source": "mixed"}, {"source": None}).source == "mixed"
