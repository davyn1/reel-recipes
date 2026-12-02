def queue(api, **params):
    response = api.get("/api/review", params=params)
    assert response.status_code == 200
    return response.json()


def test_queue_lists_pending_recipes_with_reasons(api):
    body = queue(api)
    assert body["total"] == 2
    stew, smoothie = body["items"]
    assert (stew["title"], stew["review_status"]) == ("Fake Mystery Stew", "pending")
    assert stew["review_reason"] == (
        "most ingredients have no quantity and no note excusing it (to taste, optional, to serve, garnish); "
        "servings couldn't be read as a number or range; prep time couldn't be read as minutes"
    )
    assert "most_ingredients_unquantified" in stew["flags"]
    assert smoothie["review_reason"] == "no ingredients; no steps"


def test_queue_items_are_complete_for_checking_against_the_reel(api):
    stew = queue(api)["items"][0]
    assert stew["reel_url"] == "https://www.instagram.com/reel/FAKE002/"
    assert [i["item"] for i in stew["ingredients"]] == ["beef", "carrots", "stock"]
    assert stew["servings"] == {"text": "a crowd", "min": None, "max": None}


def test_decided_recipes_leave_the_queue_but_can_be_listed(api):
    api.set_status("Fake Mystery Stew", "approved")
    api.set_status("Fake Smoothie", "rejected")
    assert queue(api)["total"] == 0
    assert [r["title"] for r in queue(api, status="approved")["items"]] == ["Fake Mystery Stew"]
    assert [r["title"] for r in queue(api, status="rejected")["items"]] == ["Fake Smoothie"]
    assert queue(api, status="all")["total"] == 2


def test_recipes_that_never_needed_review_are_never_in_it(api):
    titles = [r["title"] for r in queue(api, status="all")["items"]]
    assert "Fake Garlic Noodles" not in titles and "Fake Chili Oil" not in titles


def test_unknown_status_is_refused(api):
    assert api.get("/api/review", params={"status": "maybe"}).status_code == 422


def decide(api, title, status):
    return api.post(f"/api/review/{api.recipe_id(title)}", json={"status": status})


def test_approving_moves_a_recipe_into_browse(api):
    response = decide(api, "Fake Mystery Stew", "approved")
    assert response.status_code == 200
    assert response.json()["review_status"] == "approved"
    assert [r["title"] for r in queue(api)["items"]] == ["Fake Smoothie"]
    titles = [r["title"] for r in api.get("/api/recipes").json()["items"]]
    assert "Fake Mystery Stew" in titles
    assert api.get(f"/api/recipes/{api.recipe_id('Fake Mystery Stew')}").status_code == 200


def test_rejecting_keeps_a_recipe_out_of_browse_but_stored(api):
    assert decide(api, "Fake Smoothie", "rejected").json()["review_status"] == "rejected"
    assert "Fake Smoothie" not in [r["title"] for r in api.get("/api/recipes").json()["items"]]
    assert [r["title"] for r in queue(api, status="rejected")["items"]] == ["Fake Smoothie"]


def test_a_decision_can_be_undone(api):
    decide(api, "Fake Smoothie", "rejected")
    assert decide(api, "Fake Smoothie", "pending").json()["review_status"] == "pending"
    assert queue(api)["total"] == 2


def test_decision_is_stored_with_a_time(api):
    from sqlalchemy.orm import Session

    from app import models

    decide(api, "Fake Smoothie", "approved")
    with Session(api.engine) as session:
        recipe = session.get(models.Recipe, api.recipe_id("Fake Smoothie"))
        assert recipe.review_status == "approved" and recipe.reviewed_at is not None


def test_unflagged_missing_and_bad_requests(api):
    noodles = api.recipe_id("Fake Garlic Noodles")
    assert api.post(f"/api/review/{noodles}", json={"status": "approved"}).status_code == 409
    assert api.post("/api/review/9999", json={"status": "approved"}).status_code == 404
    stew = api.recipe_id("Fake Mystery Stew")
    assert api.post(f"/api/review/{stew}", json={"status": "maybe"}).status_code == 422
    assert api.post(f"/api/review/{stew}", json={}).status_code == 422
    assert queue(api)["total"] == 2  # nothing changed
