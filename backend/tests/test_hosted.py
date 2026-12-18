"""The hosted app: one port for the API and frontend, nothing served without the password."""

import base64

import pytest
from fastapi.testclient import TestClient

from app.hosted import create_app

PASSWORD = "correct horse battery"


def auth(password: str, user: str = "cook") -> dict[str, str]:
    token = base64.b64encode(f"{user}:{password}".encode()).decode()
    return {"Authorization": f"Basic {token}"}


@pytest.fixture
def dist(tmp_path):
    (tmp_path / "index.html").write_text("<!doctype html><title>reel-recipes</title>")
    (tmp_path / "icon-192.png").write_bytes(b"fake png")
    (tmp_path / "manifest.webmanifest").write_text('{"name": "Reel Recipes"}')
    return tmp_path


@pytest.fixture
def client(dist, api):  # `api` points the API at a fresh database of fake recipes
    return TestClient(create_app(PASSWORD, dist))


@pytest.mark.parametrize("path", ["/", "/index.html", "/api/recipes", "/api/review"])
def test_everything_needs_the_password(client, path):
    response = client.get(path)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"].startswith("Basic")


def test_review_decisions_need_the_password(client):
    assert client.post("/api/review/1", json={"status": "approved"}).status_code == 401


@pytest.mark.parametrize(
    "headers",
    [
        auth("wrong password!"),
        auth(""),
        {"Authorization": "Bearer " + PASSWORD},
        {"Authorization": "Basic not-base64!"},
    ],
)
def test_wrong_or_malformed_credentials_are_refused(client, headers):
    assert client.get("/api/recipes", headers=headers).status_code == 401


def test_the_password_opens_the_api_and_frontend(client):
    assert client.get("/api/recipes", headers=auth(PASSWORD)).status_code == 200
    page = client.get("/", headers=auth(PASSWORD, user="anyone"))
    assert page.status_code == 200
    assert "reel-recipes" in page.text


def test_health_check_stays_open(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_the_app_icon_and_manifest_stay_open_for_the_home_screen(client):
    assert client.get("/icon-192.png").content == b"fake png"
    assert client.get("/manifest.webmanifest").json() == {"name": "Reel Recipes"}
    # Only those exact files: anything else, even another image, still needs the password
    assert client.get("/icon-192.png/../index.html").status_code == 401
    assert client.get("/other.png").status_code == 401


@pytest.mark.parametrize("password", [None, "", "short"])
def test_refuses_to_start_without_a_real_password(dist, password):
    with pytest.raises(RuntimeError, match="REEL_RECIPES_PASSWORD"):
        create_app(password, dist)


def test_refuses_to_start_without_a_built_frontend(tmp_path):
    with pytest.raises(RuntimeError, match="npm run build"):
        create_app(PASSWORD, tmp_path)


def test_muses_upload_gets_past_the_password_and_the_endpoint_checks_its_token(client, monkeypatch):
    monkeypatch.setenv("REEL_RECIPES_IMPORT_TOKEN", "fake-upload-token-for-tests-only")
    export = '[{"reel_url": "https://www.instagram.com/reel/GATE1/", "title": "Gate Soup", "steps": ["Stir."]}]'
    good = client.post("/api/import", content=export, headers={"Authorization": "Bearer fake-upload-token-for-tests-only"})
    assert good.status_code == 200 and good.json()["file"].startswith("upload-")
    wrong = client.post("/api/import", content=export, headers={"Authorization": "Bearer wrong"})
    assert wrong.status_code == 401 and "upload token" in wrong.text  # refused by the endpoint, not the gate


@pytest.mark.parametrize("method, path, headers", [
    ("post", "/api/import", {}),  # no token: the password is needed
    ("get", "/api/import", {"Authorization": "Bearer anything"}),  # only POST
    ("get", "/api/recipes", {"Authorization": "Bearer anything"}),  # the token opens nothing else
    ("post", "/api/review/1", {"Authorization": "Bearer anything"}),
])
def test_a_bearer_token_opens_nothing_but_the_upload(client, method, path, headers):
    response = getattr(client, method)(path, headers=headers)
    assert response.status_code == 401 and "Password" in response.text
