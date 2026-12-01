import pytest

from app.importer import parse
from app.importer.parse import ExportParseError, find_export_files, load_file
from tests.conftest import recipe


def test_valid_records_are_kept_with_their_original_json(write_export):
    record = recipe(servings="4-6", extra_field="kept in raw")
    parsed = load_file(write_export([record]))
    assert parsed.rejected == []
    [r] = parsed.records
    assert (r.source_file, r.index) == ("recipes.json", 0)
    assert r.raw == record
    assert r.recipe.servings.max == 6


def test_broken_records_are_rejected_with_index_and_reason(write_export):
    records = [recipe(), "just text", recipe(reel_url=None), {"title": "No URL"}, recipe(reel_url="https://www.instagram.com/reel/B/")]
    parsed = load_file(write_export(records))
    assert [r.index for r in parsed.records] == [0, 4]
    assert [(r.index, r.reason) for r in parsed.rejected] == [
        (1, "record is a str, not an object"),
        (2, "no reel_url"),
        (3, "no reel_url"),
    ]
    assert parsed.rejected[0].raw == "just text"
    assert parsed.rejected[2].raw == {"title": "No URL"}


def test_invalid_json_stops_with_line_and_column(write_export):
    path = write_export('[\n  {"reel_url": "https://www.instagram.com/reel/A/",}\n]')
    with pytest.raises(ExportParseError, match=r"line 2, column 52"):
        load_file(path)


def test_top_level_must_be_a_list(write_export):
    with pytest.raises(ExportParseError, match="expected a JSON list"):
        load_file(write_export({"reel_url": "https://www.instagram.com/reel/A/"}))


def test_recipes_wrapper_is_accepted(write_export):
    parsed = load_file(write_export({"recipes": [recipe()]}))
    assert len(parsed.records) == 1


def test_not_utf8_is_a_parse_error(tmp_path):
    path = tmp_path / "recipes.json"
    path.write_bytes(b'[{"title": "caf\xe9"}]')
    with pytest.raises(ExportParseError, match="not UTF-8"):
        load_file(path)


def test_byte_order_mark_is_fine(tmp_path):
    path = tmp_path / "recipes.json"
    path.write_text('[{"reel_url": "https://www.instagram.com/reel/A/"}]', encoding="utf-8-sig")
    assert len(load_file(path).records) == 1


def test_export_files_are_found_by_name(tmp_path, monkeypatch):
    for name in ("wanna-cook-recipes.json", "recipes-2026-11.json", "notes.txt"):
        (tmp_path / name).write_text("[]", encoding="utf-8")
    monkeypatch.setattr(parse, "DATA_DIR", tmp_path)
    assert [p.name for p in find_export_files()] == ["recipes-2026-11.json", "wanna-cook-recipes.json"]
