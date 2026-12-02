"""Shared test helpers. Tests use made-up recipes only, never files from data/."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.api.deps import get_session
from app.db import make_engine
from app.importer.run import import_files
from app.main import app


def recipe(**overrides):
    """A complete, valid Muse record. Override fields to make it messy."""
    base = {
        "reel_url": "https://www.instagram.com/reel/TEST1/",
        "title": "Test Garlic Noodles",
        "creator": "test_cook",
        "ingredients": [
            {"item": "noodles", "quantity": 200, "unit": "g", "notes": None},
            {"item": "garlic", "quantity": "4", "unit": "cloves", "notes": "minced"},
            {"item": "butter", "quantity": "2", "unit": "tbsp", "notes": None},
            {"item": "salt", "quantity": None, "unit": None, "notes": "to taste"},
        ],
        "steps": ["Boil the noodles.", "Fry the garlic in butter.", "Toss together and season."],
        "servings": 2,
        "prep_minutes": 5,
        "cook_minutes": 15,
        "tags": ["noodles", "quick"],
    }
    base.update(overrides)
    return base


@pytest.fixture
def write_export(tmp_path):
    def _write(records, name="recipes.json"):
        path = tmp_path / name
        path.write_text(records if isinstance(records, str) else json.dumps(records), encoding="utf-8")
        return path

    return _write


SAMPLE_EXPORT = Path(__file__).parent / "fixtures" / "sample_export.json"


class Api:
    """A test client on a fresh database holding the fake sample export."""

    def __init__(self, engine):
        self.engine = engine
        self.client = TestClient(app)

    def get(self, url, **kwargs):
        return self.client.get(url, **kwargs)

    def post(self, url, **kwargs):
        return self.client.post(url, **kwargs)

    def recipe_id(self, title):
        with Session(self.engine) as session:
            return session.scalar(select(models.Recipe.id).where(models.Recipe.title == title))

    def set_status(self, title, status):
        with Session(self.engine) as session, session.begin():
            session.scalar(select(models.Recipe).where(models.Recipe.title == title)).review_status = status

    def add(self, *records):
        """Import more made-up records into the test database."""
        folder = Path(self.engine.url.database).parent
        path = folder / f"extra{len(list(folder.glob('extra*.json')))}.json"
        path.write_text(json.dumps(list(records)), encoding="utf-8")
        with Session(self.engine) as session, session.begin():
            import_files(session, [path])


@pytest.fixture
def api(tmp_path):
    engine = make_engine(tmp_path / "api.db")
    with Session(engine) as session, session.begin():
        import_files(session, [SAMPLE_EXPORT])

    def session_override():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = session_override
    yield Api(engine)
    app.dependency_overrides.clear()
    engine.dispose()
