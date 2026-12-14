import pytest

from tests.conftest import recipe


def search(api, q, **params):
    response = api.get("/api/recipes", params={"q": q, **params})
    assert response.status_code == 200
    return [r["title"] for r in response.json()["items"]]


@pytest.mark.parametrize("q", ["noodles", "Noodles", "NOODLES", "  noodles! "])
def test_title_search_ignores_case_and_punctuation(api, q):
    assert search(api, q) == ["Fake Garlic Noodles"]


@pytest.mark.parametrize("q", ["garlic", "Garlic", "GARLIC"])
def test_ingredient_search_ignores_case(api, q):
    # "garlic" is in the noodles' title and ingredients; chili oil has neither
    assert search(api, q) == ["Fake Garlic Noodles"]


def test_matches_an_ingredient_not_in_the_title(api):
    assert search(api, "chili flakes") == ["Fake Chili Oil"]
    assert search(api, "Oil") == ["Fake Chili Oil"]  # title and the "oil" ingredient: listed once


def test_partial_words_match(api):
    api.add(recipe(reel_url="https://www.instagram.com/reel/TOM/", title="Summer Salad",
                   ingredients=[{"item": "Cherry Tomatoes", "quantity": 1, "unit": "cup"}]))
    assert search(api, "Tomato") == ["Summer Salad"]
    assert search(api, "tomato") == ["Summer Salad"]
    assert search(api, "cherry tom") == ["Summer Salad"]


def test_accents_and_unicode_forms(api):
    api.add(recipe(reel_url="https://www.instagram.com/reel/JAL/", title="Jalapeño Potato Salad"))
    assert search(api, "JALAPEÑO") == ["Jalapeño Potato Salad"]
    assert search(api, "jalapen") == []  # accents aren't stripped: ñ is not n


def test_pending_and_rejected_recipes_are_not_found(api):
    assert search(api, "stew") == []  # pending
    api.set_status("Fake Mystery Stew", "approved")
    assert search(api, "stew") == ["Fake Mystery Stew"]
    api.set_status("Fake Mystery Stew", "rejected")
    assert search(api, "beef") == []


def test_like_wildcards_are_literal(api):
    api.add(recipe(reel_url="https://www.instagram.com/reel/WILD/", title="a_b recipe"))
    assert search(api, "a_b") == ["a_b recipe"]
    assert search(api, "%") == search(api, "")  # no letters or digits: ignored, plain browse
    assert search(api, "a%b") == []


def test_no_match(api):
    assert search(api, "durian") == []


def test_search_is_paginated_with_totals(api):
    api.add(*[recipe(reel_url=f"https://www.instagram.com/reel/S{i}/", title=f"Soup {i}") for i in range(5)])
    body = api.get("/api/recipes", params={"q": "soup", "page_size": 2}).json()
    assert (body["total"], body["pages"], len(body["items"])) == (5, 3, 2)


def test_overlong_query_is_refused(api):
    assert api.get("/api/recipes", params={"q": "x" * 201}).status_code == 422


def plural_kitchen(api):
    for n, (title, item) in enumerate([
        ("Summer Salad", "Cherry tomato"),
        ("Berry Crumble", "Strawberry"),
        ("Blueberry Muffins", "Blueberries"),
        ("Braised Short Rib", "Bay leaf"),
        ("Peach Cobbler", "Peach"),
    ]):
        api.add(recipe(reel_url=f"https://www.instagram.com/reel/PL{n}/", title=title,
                       ingredients=[{"item": item, "quantity": 1, "unit": None}]))


@pytest.mark.parametrize("q, found", [
    ("tomatoes", ["Summer Salad"]),  # plural query, singular ingredient
    ("Tomato", ["Summer Salad"]),
    ("berries", ["Berry Crumble", "Blueberry Muffins"]),  # -ies: berry and blueberries
    ("berry", ["Berry Crumble", "Blueberry Muffins"]),  # -y: finds "blueberries" too
    ("bay leaves", ["Braised Short Rib"]),  # -ves
    ("peaches", ["Peach Cobbler"]),  # -ches
    ("muffin", ["Blueberry Muffins"]),
])
def test_singular_and_plural_find_each_other(api, q, found):
    plural_kitchen(api)
    assert search(api, q) == found


def test_plural_forms_never_hide_what_the_plain_query_finds(api):
    plural_kitchen(api)
    assert search(api, "noodles") == ["Fake Garlic Noodles"]  # "noodle" would find it too
    assert search(api, "short ribs") == ["Braised Short Rib"]
