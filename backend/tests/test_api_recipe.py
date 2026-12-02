def test_recipe_view_has_everything(api):
    noodles_id = api.recipe_id("Fake Garlic Noodles")
    response = api.get(f"/api/recipes/{noodles_id}")
    assert response.status_code == 200
    r = response.json()
    assert (r["id"], r["title"], r["creator"]) == (noodles_id, "Fake Garlic Noodles", "fake_cook_one")
    assert r["reel_url"] == "https://www.instagram.com/reel/FAKE001/"
    assert r["servings"] == {"text": "2", "min": 2, "max": 2}
    assert r["prep_minutes"] == {"text": "5", "min": 5, "max": 5}
    assert r["cook_minutes"] == {"text": "15 min", "min": 15, "max": 15}
    assert r["steps"] == ["Boil the noodles.", "Fry the garlic.", "Toss and season."]
    assert r["tags"] == [{"tag": "Noodles", "normalized": "noodles"}, {"tag": "quick", "normalized": "quick"}]
    assert r["ingredients"] == [
        {"position": 0, "item": "noodles", "item_normalized": "noodles", "quantity": {"text": "200", "min": 200, "max": 200},
         "unit": "g", "unit_normalized": "g", "notes": None},
        {"position": 1, "item": "garlic", "item_normalized": "garlic", "quantity": {"text": "4", "min": 4, "max": 4},
         "unit": "cloves", "unit_normalized": "clove", "notes": "minced"},
        {"position": 2, "item": "salt", "item_normalized": "salt", "quantity": {"text": None, "min": None, "max": None},
         "unit": None, "unit_normalized": None, "notes": "to taste"},
    ]
    assert (r["flags"], r["review_status"], r["review_reason"]) == ([], None, None)


def test_ranges_and_missing_values_are_sent_as_stored(api):
    r = api.get(f"/api/recipes/{api.recipe_id('Fake Chili Oil')}").json()
    assert r["cook_minutes"] == {"text": "10-15 min", "min": 10, "max": 15}
    assert r["servings"] == {"text": None, "min": None, "max": None}  # unknown stays unknown
    assert r["ingredients"][0]["quantity"] == {"text": "1/2", "min": 0.5, "max": 0.5}
    assert r["tags"] == []


def test_pending_and_rejected_recipes_are_not_found_here(api):
    stew = api.recipe_id("Fake Mystery Stew")
    assert api.get(f"/api/recipes/{stew}").status_code == 404
    api.set_status("Fake Mystery Stew", "rejected")
    assert api.get(f"/api/recipes/{stew}").status_code == 404


def test_an_approved_recipe_shows_its_review(api):
    api.set_status("Fake Mystery Stew", "approved")
    r = api.get(f"/api/recipes/{api.recipe_id('Fake Mystery Stew')}").json()
    assert r["review_status"] == "approved"
    assert "most ingredients have no quantity" in r["review_reason"]
    assert r["servings"] == {"text": "a crowd", "min": None, "max": None}


def test_missing_and_bad_ids(api):
    assert api.get("/api/recipes/9999").status_code == 404
    assert api.get("/api/recipes/abc").status_code == 422
