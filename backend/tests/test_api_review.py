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
