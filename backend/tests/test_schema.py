import pytest
from pydantic import ValidationError

from app.importer.schema import Amount, Recipe
from tests.conftest import recipe


def test_complete_record_reads_cleanly():
    r = Recipe.model_validate(recipe())
    assert r.title == "Test Garlic Noodles"
    assert r.ingredients[0].quantity == Amount(text="200", min=200, max=200)
    assert r.ingredients[1].quantity == Amount(text="4", min=4, max=4)
    assert r.ingredients[3].quantity == Amount()
    assert r.ingredients[3].notes == "to taste"
    assert r.servings == Amount(text="2", min=2, max=2)
    assert len(r.steps) == 3 and r.unreadable == []


@pytest.mark.parametrize("record, reason", [
    (recipe(reel_url=None), "no reel_url"),
    (recipe(reel_url="   "), "no reel_url"),
    ({k: v for k, v in recipe().items() if k != "reel_url"}, "no reel_url"),
    (recipe(reel_url=123), "reel_url is a int, not text"),
    (["not", "an", "object"], "record is a list, not an object"),
    ("text", "record is a str, not an object"),
])
def test_only_structurally_broken_records_fail(record, reason):
    with pytest.raises(ValidationError) as e:
        Recipe.model_validate(record)
    assert reason in str(e.value)


def test_reel_url_is_normalized():
    r = Recipe.model_validate(recipe(reel_url=" https://instagram.com/p/TEST1?igsh=x "))
    assert r.reel_url == "https://www.instagram.com/reel/TEST1/"


def test_empty_strings_and_nulls_both_mean_unknown():
    r = Recipe.model_validate(recipe(title="  ", creator=None, servings="", prep_minutes=None))
    assert r.title is None and r.creator is None
    assert r.servings == Amount() and r.prep_minutes == Amount()


def test_missing_fields_are_left_empty_not_filled_in():
    r = Recipe.model_validate({"reel_url": "https://www.instagram.com/reel/X/"})
    assert r.title is None and r.ingredients == [] and r.steps == [] and r.tags == []
    assert r.servings == Amount() and r.cook_minutes == Amount()


def test_quantity_text_is_kept_when_not_a_number():
    r = Recipe.model_validate(recipe(ingredients=[{"item": "salt", "quantity": "a pinch"}]))
    q = r.ingredients[0].quantity
    assert (q.text, q.min, q.max, q.unparsed) == ("a pinch", None, None, True)


def test_quantity_ranges_and_fractions():
    r = Recipe.model_validate(recipe(ingredients=[
        {"item": "eggs", "quantity": "2-3"}, {"item": "milk", "quantity": "1 1/2"}, {"item": "oil", "quantity": 0.5},
    ]))
    assert [(i.quantity.min, i.quantity.max) for i in r.ingredients] == [(2, 3), (1.5, 1.5), (0.5, 0.5)]
    assert r.ingredients[1].quantity.text == "1 1/2"


@pytest.mark.parametrize("value", [-1, True, float("nan")])
def test_impossible_numbers_are_kept_as_text_only(value):
    q = Recipe.model_validate(recipe(ingredients=[{"item": "x", "quantity": value}])).ingredients[0].quantity
    assert q.text is not None and q.min is None


def test_servings_and_times_parse_ranges_and_units():
    r = Recipe.model_validate(recipe(servings="4-6", prep_minutes="1h 30m", cook_minutes="1 hr"))
    assert (r.servings.min, r.servings.max) == (4, 6)
    assert (r.prep_minutes.min, r.cook_minutes.min) == (90, 60)
    assert r.prep_minutes.text == "1h 30m"


def test_unreadable_servings_and_times_keep_their_text():
    r = Recipe.model_validate(recipe(servings="a crowd", cook_minutes="overnight"))
    assert r.servings == Amount(text="a crowd")
    assert r.cook_minutes.unparsed


def test_ingredients_that_arent_objects_are_left_out_and_noted():
    r = Recipe.model_validate(recipe(ingredients=[{"item": "rice", "quantity": 1}, "2 cups water", None]))
    assert [i.item for i in r.ingredients] == ["rice"]
    assert r.unreadable == ["ingredients"]


def test_ingredients_as_one_string_is_unreadable():
    r = Recipe.model_validate(recipe(ingredients="rice, water"))
    assert r.ingredients == [] and r.unreadable == ["ingredients"]


def test_steps_are_stripped_and_blank_steps_dropped():
    r = Recipe.model_validate(recipe(steps=["  Boil.  ", "", "Serve."]))
    assert r.steps == ["Boil.", "Serve."] and r.unreadable == []


def test_steps_that_arent_text_are_noted():
    assert Recipe.model_validate(recipe(steps="Boil, then serve.")).unreadable == ["steps"]
    r = Recipe.model_validate(recipe(steps=["Boil.", {"step": 2}]))
    assert r.steps == ["Boil."] and r.unreadable == ["steps"]


def test_tags_keep_their_original_form_with_a_lowercase_list_for_search():
    r = Recipe.model_validate(recipe(tags=["Italian", "vegan ", "Vegan", ""]))
    assert r.tags == ["Italian", "vegan", "Vegan"]
    assert r.tags_normalized == ["italian", "vegan"]
    assert r.model_dump()["tags_normalized"] == ["italian", "vegan"]


def test_source_is_kept_when_muse_sends_it():
    assert Recipe.model_validate(recipe(source=" mixed ")).source == "mixed"
    assert Recipe.model_validate(recipe()).source is None


def test_extra_keys_are_ignored_and_unreadable_cannot_be_injected():
    r = Recipe.model_validate(recipe(calories=500, unreadable=["fake"]))
    assert r.unreadable == []


def test_dedupe_key_ignores_case_punctuation_and_spacing():
    a = Recipe.model_validate(recipe(title="Grandma’s  Garlic Noodles!"))
    b = Recipe.model_validate(recipe(title="grandma's garlic noodles", reel_url="https://www.instagram.com/p/TEST1/"))
    c = Recipe.model_validate(recipe(title="Chili Oil"))
    assert a.dedupe_key == b.dedupe_key
    assert a.dedupe_key != c.dedupe_key


def test_repeated_ingredients_are_never_merged():
    """The same item can be used twice (bread crumbs in the mix and for coating)."""
    r = Recipe.model_validate(recipe(ingredients=[
        {"item": "Bread crumbs", "quantity": "1/4", "unit": "cup"},
        {"item": "Eggs", "quantity": "2"},
        {"item": "Bread crumbs", "notes": "for coating"},
    ]))
    assert [(i.item, i.quantity.text, i.notes) for i in r.ingredients] == [
        ("Bread crumbs", "1/4", None), ("Eggs", "2", None), ("Bread crumbs", None, "for coating"),
    ]


def test_times_are_never_derived_from_steps():
    r = Recipe.model_validate(recipe(
        prep_minutes=None, cook_minutes=None,
        steps=["Marinate for 1 hr.", "Bake for 25 minutes, then rest 10 mins."],
    ))
    assert r.prep_minutes == Amount() and r.cook_minutes == Amount()


def test_ingredient_names_are_normalized_for_search():
    r = Recipe.model_validate(recipe(ingredients=[{"item": " Cherry  Tomatoes, "}, {"item": "Jalapeño"}, {"item": "!"}, {}]))
    assert [i.item_normalized for i in r.ingredients] == ["cherry tomatoes", "jalapeño", None, None]
    assert r.ingredients[0].item == "Cherry  Tomatoes,"
