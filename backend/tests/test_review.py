from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.db import make_engine
from app.importer.run import main as import_main
from app.review import ReviewError, flagged_recipes, main, set_review_status

SAMPLE = Path(__file__).parent / "fixtures" / "sample_export.json"


@pytest.fixture
def db(tmp_path, capsys):
    path = tmp_path / "test.db"
    assert import_main([str(SAMPLE), "--db", str(path)]) == 0
    capsys.readouterr()
    return path


def recipe_id(db, title):
    engine = make_engine(db)
    with Session(engine) as session:
        found = session.scalar(select(models.Recipe.id).where(models.Recipe.title == title))
    engine.dispose()
    return found


def statuses(db):
    engine = make_engine(db)
    with Session(engine) as session:
        result = {r.title: r.review_status for r in flagged_recipes(session, include_decided=True)}
    engine.dispose()
    return result


def test_list_shows_pending_recipes_with_reasons(db, capsys):
    assert main(["--db", str(db)]) == 0
    out = capsys.readouterr().out
    assert "[pending]  Fake Mystery Stew" in out and "[pending]  Fake Smoothie" in out
    assert "no ingredients; no steps" in out
    assert "Fake Garlic Noodles" not in out


def test_approve_and_reject(db, capsys):
    stew, smoothie = recipe_id(db, "Fake Mystery Stew"), recipe_id(db, "Fake Smoothie")
    assert main(["approve", str(stew), "--db", str(db)]) == 0
    assert main(["reject", str(smoothie), "--db", str(db)]) == 0
    assert statuses(db) == {"Fake Mystery Stew": "approved", "Fake Smoothie": "rejected"}
    capsys.readouterr()
    assert main(["--db", str(db)]) == 0
    assert "Nothing to review." in capsys.readouterr().out
    assert main(["pending", str(stew), "--db", str(db)]) == 0
    assert statuses(db)["Fake Mystery Stew"] == "pending"


def test_decisions_survive_reimport(db, capsys):
    assert main(["approve", str(recipe_id(db, "Fake Smoothie")), "--db", str(db)]) == 0
    assert import_main([str(SAMPLE), "--db", str(db)]) == 0
    assert statuses(db)["Fake Smoothie"] == "approved"


def test_a_bad_id_changes_nothing(db, capsys):
    stew, noodles = recipe_id(db, "Fake Mystery Stew"), recipe_id(db, "Fake Garlic Noodles")
    assert main(["approve", str(stew), "999", "--db", str(db)]) == 1
    assert "no recipe 999" in capsys.readouterr().out
    assert main(["approve", str(stew), str(noodles), "--db", str(db)]) == 1
    assert "wasn't flagged" in capsys.readouterr().out
    assert statuses(db)["Fake Mystery Stew"] == "pending"


def test_unknown_status_is_refused():
    engine = make_engine(":memory:")
    with Session(engine) as session, pytest.raises(ReviewError):
        set_review_status(session, [], "maybe")
    engine.dispose()
