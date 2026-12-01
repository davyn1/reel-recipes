from pathlib import Path

from app.importer.check import main

SAMPLE = Path(__file__).parent / "fixtures" / "sample_export.json"


def test_check_summarizes_the_sample_export(capsys):
    assert main([str(SAMPLE)]) == 0
    out = capsys.readouterr().out
    assert "7 records in 1 file(s)" in out
    assert "ok:           2" in out
    assert "needs review: 2" in out
    assert "rejected:     2" in out
    assert "duplicates:   1" in out
    assert "sample_export.json#5: no reel_url" in out
    assert "sample_export.json#6: record is a str, not an object" in out
    assert "(same as #0 in sample_export.json)" in out
    assert "most_ingredients_unquantified [review] (1)" in out
    assert "no_ingredients [review] (1)" in out


def test_check_can_list_one_flag(capsys):
    assert main([str(SAMPLE), "--flag", "servings_unparsed"]) == 0
    out = capsys.readouterr().out
    assert "servings_unparsed [review] (1)" in out
    assert "Fake Mystery Stew" in out
    assert "Rejected:" not in out


def test_check_reports_a_broken_file(write_export, capsys):
    assert main([str(write_export("[{"))]) == 1
    assert "PARSE ERROR" in capsys.readouterr().out


def test_check_each_lists_every_record_in_order(capsys):
    assert main([str(SAMPLE), "--each"]) == 0
    out = capsys.readouterr().out
    order = [out.index(f"sample_export.json#{i}") for i in range(7)]
    assert order == sorted(order)
    assert "sample_export.json#0  Fake Garlic Noodles\n    IMPORTED" in out
    assert "DUPLICATE of #0 in sample_export.json: not imported" in out
    assert "NEEDS REVIEW: no ingredients; no steps" in out
    assert "sample_export.json#5  REJECTED: no reel_url" in out
    assert "2 of 3 ingredients lack an excused quantity" in out
