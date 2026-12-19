"""Import Muse exports into the database, then print what happened to every record.

    python -m app.importer.run [file] [--db PATH]

Every file is read and validated before anything is written: a file that isn't valid JSON
stops the import and nothing is stored. Then, in one transaction:

- valid recipes are stored with their original JSON; those needing review get status "pending"
  and their reasons;
- rejected records are stored with their reason and original JSON (once per distinct record);
- a recipe whose reel and title are already stored is skipped as a duplicate. The first one is
  kept, along with any review decision made on it, so importing the same file again changes
  nothing.
"""

import argparse
import hashlib
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import models
from app.config import DB_PATH
from app.db import make_engine
from app.importer.flags import classify
from app.importer.parse import EXPORT_GLOB, ExportParseError, ParsedFile, ParsedRecord, find_export_files, load_file
from app.importer.schema import Amount, normalize_title


@dataclass
class Outcome:
    source_file: str
    index: int
    title: str | None
    reason: str | None = None  # why it was flagged, rejected or skipped
    recipe_id: int | None = None


@dataclass
class ImportSummary:
    imported: list[Outcome] = field(default_factory=list)  # stored, ready to use
    flagged: list[Outcome] = field(default_factory=list)  # stored, pending review
    rejected: list[Outcome] = field(default_factory=list)  # not a recipe; stored as sent
    duplicates: list[Outcome] = field(default_factory=list)  # already stored; skipped


def raw_text(raw: Any) -> str:
    """The record as Muse sent it: same keys, order and values (JSON whitespace isn't kept)."""
    return json.dumps(raw, ensure_ascii=False)


def _amount_columns(prefix: str, amount: Amount) -> dict[str, Any]:
    return {f"{prefix}_text": amount.text, f"{prefix}_min": amount.min, f"{prefix}_max": amount.max}


def _find_recipe(session: Session, reel_url: str, title_normalized: str) -> models.Recipe | None:
    return session.scalar(
        select(models.Recipe)
        .join(models.Reel)
        .where(models.Reel.url == reel_url, models.Recipe.title_normalized == title_normalized)
    )


def _get_or_add_reel(session: Session, url: str) -> models.Reel:
    reel = session.scalar(select(models.Reel).where(models.Reel.url == url))
    if reel is None:
        reel = models.Reel(url=url)
        session.add(reel)
    return reel


def _duplicate_reason(existing: models.Recipe, r: ParsedRecord) -> str:
    where = f"{existing.source_file}#{existing.source_index} (recipe {existing.id})"
    if json.loads(existing.raw_json) == r.raw:
        if (existing.source_file, existing.source_index) == (r.source_file, r.index):
            return f"already imported, unchanged (recipe {existing.id})"
        return f"same record as {where}, already imported"
    return f"same reel and title as {where}, but different content; the first one is kept"


def _add_recipe(session: Session, r: ParsedRecord) -> tuple[models.Recipe, str | None]:
    recipe = r.recipe
    c = classify(recipe)
    row = models.Recipe(
        reel=_get_or_add_reel(session, recipe.reel_url),
        title=recipe.title,
        title_normalized=normalize_title(recipe.title),
        creator=recipe.creator,
        source=recipe.source,
        **_amount_columns("servings", recipe.servings),
        **_amount_columns("prep_minutes", recipe.prep_minutes),
        **_amount_columns("cook_minutes", recipe.cook_minutes),
        flags=c.flags,
        review_status="pending" if c.status == "needs_review" else None,
        review_reason=c.review_reason,
        raw_json=raw_text(r.raw),
        source_file=r.source_file,
        source_index=r.index,
        ingredients=[
            models.Ingredient(
                position=i,
                item=ing.item,
                item_normalized=ing.item_normalized,
                quantity_text=ing.quantity.text,
                quantity_min=ing.quantity.min,
                quantity_max=ing.quantity.max,
                unit=ing.unit,
                unit_normalized=ing.unit_normalized,
                notes=ing.notes,
            )
            for i, ing in enumerate(recipe.ingredients)
        ],
        steps=[models.Step(position=i, text=text) for i, text in enumerate(recipe.steps)],
        tags=[models.Tag(position=i, tag=t, tag_normalized=t.casefold()) for i, t in enumerate(recipe.tags)],
    )
    session.add(row)
    session.flush()  # assigns the id, and makes the recipe visible to later duplicate checks
    return row, c.review_reason


def _store_rejected(session: Session, parsed: ParsedFile, summary: ImportSummary) -> None:
    for rej in parsed.rejected:
        title = rej.raw.get("title") if isinstance(rej.raw, dict) else None
        summary.rejected.append(Outcome(parsed.path.name, rej.index, title if isinstance(title, str) else None, rej.reason))
        text = raw_text(rej.raw)
        digest = hashlib.sha256(json.dumps(rej.raw, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        if session.scalar(select(models.RejectedRecord).where(models.RejectedRecord.raw_sha256 == digest)) is None:
            session.add(models.RejectedRecord(
                reason=rej.reason, raw_json=text, raw_sha256=digest,
                source_file=parsed.path.name, source_index=rej.index,
            ))
            session.flush()


def import_files(session: Session, files: list[Path]) -> ImportSummary:
    """Import into `session` (the caller commits). Raises ExportParseError before writing anything."""
    parsed_files = [load_file(path) for path in files]
    summary = ImportSummary()
    for parsed in parsed_files:
        _store_rejected(session, parsed, summary)
        for r in parsed.records:
            existing = _find_recipe(session, *r.recipe.dedupe_key)
            if existing is not None:
                summary.duplicates.append(Outcome(r.source_file, r.index, r.recipe.title, _duplicate_reason(existing, r), existing.id))
                continue
            row, review_reason = _add_recipe(session, r)
            outcome = Outcome(r.source_file, r.index, r.recipe.title, review_reason, row.id)
            (summary.flagged if review_reason else summary.imported).append(outcome)
    return summary


def database_totals(session: Session) -> dict[str, int]:
    count = lambda *where, model=models.Recipe: session.scalar(select(func.count()).select_from(model).where(*where))
    return {
        "recipes": count(),
        "reels": count(model=models.Reel),
        **{status: count(models.Recipe.review_status == status) for status in models.REVIEW_STATUSES},
        "rejected_records": count(model=models.RejectedRecord),
    }


def import_into(db: str | Path, files: list[Path]) -> tuple[ImportSummary, dict[str, int]]:
    """Import `files` into the SQLite file `db` in one transaction, and count what it then holds.
    Raises ExportParseError before writing anything."""
    engine = make_engine(db)
    try:
        with Session(engine) as session, session.begin():
            summary = import_files(session, files)
        with Session(engine) as session:
            return summary, database_totals(session)
    finally:
        engine.dispose()


def format_summary(summary: ImportSummary, totals: dict[str, int]) -> str:
    name = lambda o: f"{o.source_file}#{o.index}  {o.title or '(no title)'}"
    lines = [
        f"  imported:             {len(summary.imported)}",
        f"  flagged for review:   {len(summary.flagged)}  (stored, review status pending)",
        f"  rejected:             {len(summary.rejected)}",
        f"  skipped (duplicates): {len(summary.duplicates)}",
    ]
    if summary.flagged:
        lines += ["", "Flagged for review:"]
        lines += [f"  {name(o)}  -> recipe {o.recipe_id}\n      {o.reason}" for o in summary.flagged]
    if summary.rejected:
        lines += ["", "Rejected:"]
        lines += [f"  {name(o)}\n      {o.reason}" for o in summary.rejected]
    if summary.duplicates:
        lines += ["", "Skipped as duplicates:"]
        lines += [f"  {name(o)}\n      {o.reason}" for o in summary.duplicates]
    lines += [
        "",
        f"Database now holds {totals['recipes']} recipes from {totals['reels']} reels; review: "
        f"{totals['pending']} pending, {totals['approved']} approved, {totals['rejected']} rejected; "
        f"{totals['rejected_records']} rejected records kept.",
    ]
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", nargs="?", help=f"one export file (default: every data/{EXPORT_GLOB})")
    parser.add_argument("--db", default=DB_PATH, help=f"SQLite file (default: {DB_PATH})")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows consoles default to cp1252

    files = find_export_files(args.file)
    if not files:
        print(f"No export files found (looked for data/{EXPORT_GLOB}).")
        return 1
    try:
        summary, totals = import_into(args.db, files)
    except ExportParseError as e:
        print(f"PARSE ERROR {e}\nNothing was imported.")
        return 1
    print(f"Imported {len(files)} file(s) into {args.db}")
    print(format_summary(summary, totals))
    return 0


if __name__ == "__main__":
    sys.exit(main())
