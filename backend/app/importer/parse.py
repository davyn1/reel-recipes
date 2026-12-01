"""Load Muse export files (every data/*.json): a JSON list of recipe records (or {"recipes": [...]}).

A file that isn't valid JSON raises ExportParseError with the exact line and column; it is
never repaired. Each record is validated by the schema: records that aren't objects or have
no reel_url are rejected with a reason, and the rest are kept along with the record exactly
as Muse sent it.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from app.config import DATA_DIR
from app.importer.schema import Recipe

EXPORT_GLOB = "*.json"  # data/ holds only Muse exports, named however they were saved


class ExportParseError(Exception):
    pass


@dataclass
class ParsedRecord:
    source_file: str
    index: int
    recipe: Recipe
    raw: dict[str, Any]


@dataclass
class RejectedRecord:
    index: int
    reason: str
    raw: Any  # exactly as Muse sent it, kept so a rejection can be traced back


@dataclass
class ParsedFile:
    path: Path
    records: list[ParsedRecord] = field(default_factory=list)
    rejected: list[RejectedRecord] = field(default_factory=list)


def find_export_files(path: str | Path | None = None) -> list[Path]:
    if path is not None:
        return [Path(path)]
    return sorted(DATA_DIR.glob(EXPORT_GLOB))


def rejection_reason(error: ValidationError) -> str:
    return "; ".join(e["msg"].removeprefix("Value error, ") for e in error.errors())


def load_file(path: Path) -> ParsedFile:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as e:
        raise ExportParseError(f"{path}: not UTF-8 text") from e
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise ExportParseError(f"{path}: line {e.lineno}, column {e.colno}: {e.msg}") from e
    # Also accept {"recipes": [...]}; any other top level is refused, not guessed at.
    if isinstance(data, dict) and isinstance(data.get("recipes"), list):
        data = data["recipes"]
    if not isinstance(data, list):
        raise ExportParseError(
            f'{path}: expected a JSON list (or {{"recipes": [...]}}) at the top level, got {type(data).__name__}'
        )

    parsed = ParsedFile(path=path)
    for i, item in enumerate(data):
        try:
            recipe = Recipe.model_validate(item)
        except ValidationError as e:
            parsed.rejected.append(RejectedRecord(index=i, reason=rejection_reason(e), raw=item))
            continue
        parsed.records.append(ParsedRecord(source_file=path.name, index=i, recipe=recipe, raw=item))
    return parsed
