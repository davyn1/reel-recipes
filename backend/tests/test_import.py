import json
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import models
from app.db import make_engine
from app.importer.parse import ExportParseError
from app.importer.run import database_totals, import_files, main
from tests.conftest import recipe

SAMPLE = Path(__file__).parent / "fixtures" / "sample_export.json"
TABLES = (models.Reel, models.Recipe, models.Ingredient, models.Step, models.Tag, models.RejectedRecord)


@pytest.fixture
def engine():
    engine = make_engine(":memory:")
    yield engine
    engine.dispose()


def run_import(engine, *files):
    with Session(engine) as session, session.begin():
        return import_files(session, list(files))


def row_counts(engine):
    with Session(engine) as session:
        return {m.__tablename__: session.scalar(select(func.count()).select_from(m)) for m in TABLES}


def stored(engine, title):
    session = Session(engine)
    return session.scalar(select(models.Recipe).where(models.Recipe.title == title))


def test_sample_import_sorts_every_record(engine):
    s = run_import(engine, SAMPLE)
    assert [o.title for o in s.imported] == ["Fake Garlic Noodles", "Fake Chili Oil"]
    assert [o.title for o in s.flagged] == ["Fake Mystery Stew", "Fake Smoothie"]
    assert [(o.index, o.reason) for o in s.rejected] == [(5, "no reel_url"), (6, "record is a str, not an object")]
    assert [o.index for o in s.duplicates] == [2]
    assert "same reel and title as sample_export.json#0" in s.duplicates[0].reason
    assert row_counts(engine) == {
        "reels": 3, "recipes": 4, "ingredients": 8, "steps": 6, "tags": 4, "rejected_records": 2,
    }


def test_importing_the_same_file_twice_changes_nothing(engine):
    run_import(engine, SAMPLE)
    before = row_counts(engine)
    second = run_import(engine, SAMPLE)
    assert row_counts(engine) == before
    assert second.imported == [] and second.flagged == []
    assert len(second.duplicates) == 5  # the 4 stored recipes, plus the in-file duplicate again
    assert all("already imported" in o.reason or "different content" in o.reason for o in second.duplicates)
    assert len(second.rejected) == 2  # still reported, not stored again


def test_reimport_keeps_review_decisions(engine):
    run_import(engine, SAMPLE)
    with Session(engine) as session, session.begin():
        session.scalar(select(models.Recipe).where(models.Recipe.title == "Fake Smoothie")).review_status = "approved"
    run_import(engine, SAMPLE)
    assert stored(engine, "Fake Smoothie").review_status == "approved"


def test_two_recipes_from_one_reel_share_the_reel(engine):
    run_import(engine, SAMPLE)
    noodles, oil = stored(engine, "Fake Garlic Noodles"), stored(engine, "Fake Chili Oil")
    assert noodles.reel_id == oil.reel_id
    assert noodles.reel.url == "https://www.instagram.com/reel/FAKE001/"


def test_original_and_normalized_values_are_both_stored(engine):
    run_import(engine, SAMPLE)
    r = stored(engine, "Fake Garlic Noodles")
    garlic = r.ingredients[1]
    assert garlic.item_normalized == "garlic"
    assert (garlic.item, garlic.quantity_text, garlic.quantity_min, garlic.quantity_max) == ("garlic", "4", 4, 4)
    assert (garlic.unit, garlic.unit_normalized, garlic.notes) == ("cloves", "clove", "minced")
    assert [(t.tag, t.tag_normalized) for t in r.tags] == [("Noodles", "noodles"), ("quick", "quick")]
    assert (r.cook_minutes_text, r.cook_minutes_min) == ("15 min", 15)
    oil = stored(engine, "Fake Chili Oil")
    assert (oil.cook_minutes_text, oil.cook_minutes_min, oil.cook_minutes_max) == ("10-15 min", 10, 15)
    assert oil.ingredients[0].quantity_text == "1/2" and oil.ingredients[0].quantity_min == 0.5


def test_each_recipe_keeps_its_record_exactly_as_sent(engine):
    run_import(engine, SAMPLE)
    sent = json.loads(SAMPLE.read_text(encoding="utf-8"))
    r = stored(engine, "Fake Chili Oil")
    assert (r.source_file, r.source_index) == ("sample_export.json", 1)
    assert json.loads(r.raw_json) == sent[1]
    assert list(json.loads(r.raw_json)) == list(sent[1])  # key order too
    assert "instagram.com/p/FAKE001/" in r.raw_json  # the URL as sent, not normalized


def test_rejected_records_are_kept_with_reason_and_original(engine):
    run_import(engine, SAMPLE)
    with Session(engine) as session:
        rows = session.scalars(select(models.RejectedRecord).order_by(models.RejectedRecord.source_index)).all()
        assert [(r.source_index, r.reason) for r in rows] == [(5, "no reel_url"), (6, "record is a str, not an object")]
        assert json.loads(rows[1].raw_json) == "not a recipe object"


def test_flagged_recipes_are_pending_with_their_reasons(engine):
    run_import(engine, SAMPLE)
    stew = stored(engine, "Fake Mystery Stew")
    assert stew.review_status == "pending"
    assert "most ingredients have no quantity" in stew.review_reason
    assert "servings_unparsed" in stew.flags
    assert stored(engine, "Fake Garlic Noodles").review_status is None


def test_repeated_ingredients_are_stored_in_order(engine, write_export):
    ingredients = [{"item": "Bread crumbs", "quantity": "1/4", "unit": "cup"}, {"item": "Eggs", "quantity": 2},
                   {"item": "Bread crumbs", "notes": "for coating"}]
    run_import(engine, write_export([recipe(ingredients=ingredients)]))
    r = stored(engine, "Test Garlic Noodles")
    assert [(i.position, i.item) for i in r.ingredients] == [(0, "Bread crumbs"), (1, "Eggs"), (2, "Bread crumbs")]


def test_a_changed_record_with_the_same_reel_and_title_is_skipped_and_says_so(engine, write_export):
    run_import(engine, write_export([recipe()], "first.json"))
    s = run_import(engine, write_export([recipe(servings=4)], "second.json"))
    assert "different content; the first one is kept" in s.duplicates[0].reason
    assert stored(engine, "Test Garlic Noodles").servings_text == "2"


def test_a_broken_file_writes_nothing_even_after_good_ones(engine, write_export):
    good, broken = write_export([recipe()], "a.json"), write_export("[{", "b.json")
    with pytest.raises(ExportParseError):
        run_import(engine, good, broken)
    assert set(row_counts(engine).values()) == {0}


def test_cli_prints_the_summary_and_is_rerunnable(tmp_path, capsys):
    db = tmp_path / "test.db"
    assert main([str(SAMPLE), "--db", str(db)]) == 0
    out = capsys.readouterr().out
    assert "imported:             2" in out
    assert "flagged for review:   2" in out
    assert "rejected:             2" in out
    assert "skipped (duplicates): 1" in out
    assert "sample_export.json#5  Fake Recipe Without A Reel\n      no reel_url" in out
    assert "Database now holds 4 recipes from 3 reels; review: 2 pending" in out

    assert main([str(SAMPLE), "--db", str(db)]) == 0
    out = capsys.readouterr().out
    assert "imported:             0" in out and "skipped (duplicates): 5" in out
    assert "Database now holds 4 recipes from 3 reels" in out


def test_cli_reports_a_broken_file(tmp_path, write_export, capsys):
    assert main([str(write_export("[{")), "--db", str(tmp_path / "test.db")]) == 1
    assert "Nothing was imported" in capsys.readouterr().out


def test_totals_count_review_statuses(engine):
    run_import(engine, SAMPLE)
    with Session(engine) as session:
        assert database_totals(session) == {
            "recipes": 4, "reels": 3, "pending": 2, "approved": 0, "rejected": 0, "rejected_records": 2,
        }
