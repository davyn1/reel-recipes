"""Muse's upload: POST /api/import with the secret token imports an export as it arrives."""

import json

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from tests.conftest import recipe

TOKEN = "fake-upload-token-for-tests-only"


@pytest.fixture
def upload(api, monkeypatch):
    monkeypatch.setenv("REEL_RECIPES_IMPORT_TOKEN", TOKEN)

    def _upload(body, token=TOKEN):
        data = body if isinstance(body, (str, bytes)) else json.dumps(body)
        headers = {"Content-Type": "application/json"}
        if token is not None:
            headers["Authorization"] = f"Bearer {token}"
        return api.post("/api/import", content=data, headers=headers)

    return _upload


def folder(api):
    from pathlib import Path
    return Path(api.engine.url.database).parent


def new_dish(n=1, **overrides):
    return recipe(reel_url=f"https://www.instagram.com/reel/UPLOAD{n}/", title=f"Uploaded Dish {n}", **overrides)


def test_an_upload_is_saved_backed_up_and_imported(api, upload):
    response = upload([new_dish(1), new_dish(2, ingredients=[])])
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["imported"], body["flagged"], body["rejected"], body["duplicates"]) == (1, 1, 0, 0)
    assert body["file"].startswith("upload-") and (folder(api) / "uploads" / body["file"]).exists()
    assert len(list((folder(api) / "backups").glob("before-import-*.db"))) == 1
    assert api.get("/api/recipes", params={"q": "Uploaded Dish 1"}).json()["total"] == 1
    # the one with no ingredients waits for review, as from any import
    assert "Uploaded Dish 2" in [r["title"] for r in api.get("/api/review").json()["items"]]


def test_the_same_upload_twice_adds_nothing_and_keeps_decisions(api, upload):
    upload([new_dish(1, ingredients=[])])
    api.set_status("Uploaded Dish 1", "approved")
    body = upload([new_dish(1, ingredients=[])]).json()
    assert (body["imported"], body["flagged"], body["duplicates"]) == (0, 0, 1)
    with Session(api.engine) as session:
        assert session.scalar(select(models.Recipe.review_status).where(models.Recipe.title == "Uploaded Dish 1")) == "approved"


def test_a_wrapped_export_is_accepted(api, upload):
    assert upload({"recipes": [new_dish(3)]}).json()["imported"] == 1


@pytest.mark.parametrize("token", [None, "wrong", ""])
def test_a_missing_or_wrong_token_is_refused_and_nothing_is_saved(api, upload, token):
    response = upload([new_dish(1)], token=token)
    assert response.status_code == 401
    assert not (folder(api) / "uploads").exists()


def test_uploads_are_off_without_a_token_on_the_server(api, upload, monkeypatch):
    monkeypatch.delenv("REEL_RECIPES_IMPORT_TOKEN")
    assert upload([new_dish(1)], token="anything").status_code == 503


def test_the_demo_refuses_uploads(api, upload, monkeypatch):
    monkeypatch.setattr("app.demo.DEMO", True)
    assert upload([new_dish(1)]).status_code == 403


def test_broken_json_is_kept_as_invalid_and_imports_nothing(api, upload):
    before = api.get("/api/recipes").json()["total"]
    response = upload('[{"reel_url": "https://www.instagram.com/reel/X/",')
    assert response.status_code == 422 and "line" in response.json()["detail"]
    assert "Nothing was imported" in response.json()["detail"]
    assert len(list((folder(api) / "uploads").glob("*.invalid"))) == 1
    assert api.get("/api/recipes").json()["total"] == before


def test_not_an_export_is_refused(api, upload):
    assert upload({"hello": "world"}).status_code == 422


def test_empty_and_oversized_uploads_are_refused(api, upload, monkeypatch):
    assert upload("   ").status_code == 400
    monkeypatch.setattr("app.api.imports.MAX_UPLOAD_BYTES", 100)
    assert upload([new_dish(1)]).status_code == 413


def test_backups_before_uploads_are_capped(api, upload):
    for n in range(7):
        upload([new_dish(n)])
    assert len(list((folder(api) / "backups").glob("before-import-*.db"))) == 5
