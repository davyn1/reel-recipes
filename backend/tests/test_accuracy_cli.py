"""The accuracy CLI: init copies stored Muse records to verify, report scores them. Made-up data only."""

import json
from pathlib import Path

import pytest

from app.accuracy.__main__ import main
from app.importer.run import main as import_main

SAMPLE = Path(__file__).parent / "fixtures" / "sample_export.json"


@pytest.fixture
def db(tmp_path, capsys):
    path = tmp_path / "test.db"
    assert import_main([str(SAMPLE), "--db", str(path)]) == 0
    capsys.readouterr()
    return path


@pytest.fixture
def run(db, tmp_path, capsys):
    folder = tmp_path / "verified"

    def _run(*args):
        code = main([*args, "--db", str(db), "--dir", str(folder)])
        return code, capsys.readouterr().out

    _run.folder = folder
    return _run


def files(folder):
    return {p.name: json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))}


def verify(folder, name, **changes):
    path = folder / name
    data = json.loads(path.read_text(encoding="utf-8"))
    data.update(changes, verified=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def test_init_copies_the_muse_record_unverified(run):
    code, out = run("init", "1")
    assert code == 0
    [(name, data)] = files(run.folder).items()
    assert name == "001-fake-garlic-noodles.json"
    assert name in out
    raw = json.loads(SAMPLE.read_text(encoding="utf-8"))[0]
    assert data == {
        "verified": False,
        "compare_with": {"reel_url": "https://www.instagram.com/reel/FAKE001/", "title": "Fake Garlic Noodles"},
        **raw,
    }


def test_init_all_never_overwrites(run):
    run("init", "1")
    (run.folder / "001-fake-garlic-noodles.json").write_text('{"my": "edits"', encoding="utf-8")  # even a broken file
    code, out = run("init", "--all")
    assert code == 0
    assert (run.folder / "001-fake-garlic-noodles.json").read_text(encoding="utf-8") == '{"my": "edits"'
    texts = lambda: {p.name: p.read_text(encoding="utf-8") for p in run.folder.glob("*.json")}
    before = texts()
    assert len(before) == 4  # one per stored recipe
    code, out = run("init", "--all")
    assert texts() == before
    assert "already has a file" in out


def test_init_an_unknown_id_writes_nothing(run):
    code, out = run("init", "1", "999")
    assert code == 1
    assert "no recipe 999" in out
    assert not run.folder.exists() or not list(run.folder.glob("*.json"))


def test_init_needs_ids_or_all(run):
    with pytest.raises(SystemExit):
        run("init")


def test_report_with_nothing_verified(run):
    run("init", "--all")
    code, out = run("report")
    assert code == 0
    assert "0 verified recipe(s)" in out
    assert "not verified yet" in out
    assert "Nothing to score yet" in out


def test_report_without_a_folder_says_how_to_start(run):
    code, out = run("report")
    assert code == 1
    assert "init --all" in out


def test_report_scores_verified_files_and_lists_what_muse_got_wrong(run):
    run("init", "1")
    name = "001-fake-garlic-noodles.json"
    muse = files(run.folder)[name]
    ingredients = muse["ingredients"]
    # The "reel" says: a different quantity for the first ingredient, one more ingredient,
    # a corrected title, and one step Muse missed.
    ingredients[0] = {**ingredients[0], "quantity": "999"}
    ingredients.append({"item": "chili flakes", "quantity": "1", "unit": "tsp", "notes": None})
    verify(run.folder, name, title="Corrected Title", ingredients=ingredients, steps=muse["steps"] + ["Eat it while hot."])

    code, out = run("report")
    assert code == 0, out
    assert "1 verified recipe(s)" in out
    assert "missed ingredient: 1 tsp chili flakes" in out
    assert "quantity wrong" in out and "reel '999'" in out
    assert "missed step: Eat it while hot." in out
    assert "Corrected Title" in out  # matched through compare_with, though the title changed
    lines = {line.split()[0]: line.split() for line in out.splitlines() if line.strip().startswith(("Ingredients", "Steps"))}
    assert lines["Steps"][2] == "0" and lines["Steps"][3] == "1"  # wrong 0, missed 1


def test_report_lists_files_it_cannot_score(run):
    run.folder.mkdir()
    (run.folder / "broken.json").write_text("{\n  oops", encoding="utf-8")
    (run.folder / "list.json").write_text("[]", encoding="utf-8")
    (run.folder / "nowhere.json").write_text(
        json.dumps({"verified": True, "reel_url": "https://www.instagram.com/reel/NOPE/", "title": "Ghost"}), encoding="utf-8"
    )
    code, out = run("report")
    assert code == 1
    assert "broken.json" in out and "line 2, column 3" in out
    assert "list.json" in out and "not one recipe object" in out
    assert "nowhere.json" in out and "no stored recipe" in out
