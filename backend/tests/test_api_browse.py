from tests.conftest import recipe


def titles(response):
    return [r["title"] for r in response.json()["items"]]


def test_browse_lists_only_imported_and_approved_recipes(api):
    response = api.get("/api/recipes")
    assert response.status_code == 200
    body = response.json()
    assert titles(response) == ["Fake Chili Oil", "Fake Garlic Noodles"]  # pending stew and smoothie left out
    assert (body["total"], body["page"], body["page_size"], body["pages"]) == (2, 1, 20, 1)


def test_approved_recipes_appear_and_rejected_ones_do_not(api):
    api.set_status("Fake Smoothie", "approved")
    api.set_status("Fake Mystery Stew", "rejected")
    assert titles(api.get("/api/recipes")) == ["Fake Chili Oil", "Fake Garlic Noodles", "Fake Smoothie"]


def test_summary_fields(api):
    noodles = api.get("/api/recipes").json()["items"][1]
    assert noodles == {
        "id": api.recipe_id("Fake Garlic Noodles"),
        "title": "Fake Garlic Noodles",
        "creator": "fake_cook_one",
        "reel_url": "https://www.instagram.com/reel/FAKE001/",
        "tags": [{"tag": "Noodles", "normalized": "noodles"}, {"tag": "quick", "normalized": "quick"}],
        "ingredient_count": 3,
        "review_status": None,
    }


def test_pagination(api):
    api.add(*[recipe(reel_url=f"https://www.instagram.com/reel/PAGE{i}/", title=f"Page Test {i:02}") for i in range(25)])
    first = api.get("/api/recipes", params={"page_size": 10}).json()
    assert (first["total"], first["pages"], len(first["items"])) == (27, 3, 10)
    last = api.get("/api/recipes", params={"page": 3, "page_size": 10}).json()
    assert len(last["items"]) == 7
    seen = [r["id"] for p in (1, 2, 3) for r in api.get("/api/recipes", params={"page": p, "page_size": 10}).json()["items"]]
    assert len(seen) == len(set(seen)) == 27
    assert api.get("/api/recipes", params={"page": 9}).json()["items"] == []


def test_bad_paging_is_refused(api):
    for params in ({"page": 0}, {"page_size": 0}, {"page_size": 101}, {"page": "x"}):
        assert api.get("/api/recipes", params=params).status_code == 422
