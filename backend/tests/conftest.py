"""Shared test helpers. Tests use made-up recipes only, never files from data/."""

import json

import pytest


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
