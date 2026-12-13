"""The public demo: made-up recipes, reset on start, open without a password."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import demo, hosted, models
from app.api import deps
from app.db import make_engine
from app.hosted import create_app


def counts(engine):
    with Session(engine) as session:
        return {
            table.name: session.scalar(select(func.count()).select_from(table))
            for table in models.Base.metadata.sorted_tables
        }


def statuses(engine):
    with Session(engine) as session:
        return dict(session.execute(select(models.Recipe.title, models.Recipe.review_status)).all())


@pytest.fixture
def engine(tmp_path):
    engine = make_engine(tmp_path / "demo.db")
    yield engine
    engine.dispose()


def test_reset_fills_the_sample_with_every_review_state(engine):
    demo.reset(engine)
    found = statuses(engine)
    assert found["Crispy Chickpea Wraps"] == "approved"
    assert found["Pink Smoothie"] == "rejected"
    assert "pending" in found.values()
    assert None in found.values()  # recipes that never needed review
    # Made-up creators only
    with Session(engine) as session:
        assert all(c.startswith("demo_") for c in session.scalars(select(models.Recipe.creator)) if c)


def test_reset_undoes_visitors_changes_without_duplicating_anything(engine):
    demo.reset(engine)
    before, first = counts(engine), statuses(engine)
    with Session(engine) as session, session.begin():
        for recipe in session.scalars(select(models.Recipe).where(models.Recipe.review_status == "pending")):
            recipe.review_status = "rejected"
    demo.reset(engine)
    assert counts(engine) == before
    assert statuses(engine) == first


@pytest.fixture
def demo_app(tmp_path, engine, monkeypatch):
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist" / "index.html").write_text("<!doctype html><title>reel-recipes</title>")
    monkeypatch.setattr(hosted, "DB_PATH", tmp_path / "demo.db")
    monkeypatch.setattr(deps, "_engine", engine)
    monkeypatch.setattr(demo, "reset_periodically", lambda engine: None)
    return lambda: TestClient(create_app(None, tmp_path / "dist", public_demo=True))


def test_the_demo_needs_no_password_and_serves_the_sample(demo_app):
    client = demo_app()
    assert client.get("/").status_code == 200
    page = client.get("/api/recipes").json()
    assert page["total"] > 0
    assert client.get("/api/review").json()["total"] > 0


def test_the_demo_starts_from_the_sample_every_time(demo_app, engine):
    client = demo_app()
    pending = client.get("/api/review").json()["items"][0]
    assert client.post(f"/api/review/{pending['id']}", json={"status": "rejected"}).status_code == 200
    demo_app()  # a restart
    assert statuses(engine)[pending["title"]] == "pending"


def test_the_demo_refuses_a_database_that_isnt_a_demo_one(demo_app, monkeypatch, tmp_path):
    monkeypatch.setattr(hosted, "DB_PATH", tmp_path / "reel-recipes.db")
    with pytest.raises(RuntimeError, match="demo"):
        demo_app()
