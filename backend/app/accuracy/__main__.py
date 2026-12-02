"""The accuracy check: how well Muse read your reels, measured against recipes you verify by hand.

    python -m app.accuracy init ID [ID ...]   copy these recipes' Muse records into data/verified/
    python -m app.accuracy init --all          the same, for every recipe not copied yet
    python -m app.accuracy report              score Muse against every verified file

Verifying a file: watch the reel and correct the copy until it says what the reel says. Fix
quantities, units, steps, servings and times; add what Muse missed and delete what it made up.
Keep Muse's ingredient name when it means the right thing, and its step wording when the step
is right, since that's how they're paired. Then set "verified" to true. Leave "compare_with"
alone: it names the stored recipe to compare with, even if you correct the title.

Only files with "verified": true are scored. init never overwrites a file.
"""

import argparse
import json
import re
import sys
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.accuracy.score import CATEGORIES, FIELDS, VERDICTS, RecipeScore, accuracy, score_recipe, total
from app.config import DB_PATH, VERIFIED_DIR
from app.db import make_engine
from app.importer.schema import Recipe, normalize_title
from app.importer.urls import normalize_reel_url


class AccuracyError(Exception):
    pass


def slug(text: str | None) -> str:
    return "-".join(re.findall(r"[a-z0-9]+", (text or "untitled").lower()))[:50] or "untitled"


def stored_key(row: models.Recipe) -> tuple[str, str]:
    return row.reel.url, row.title_normalized


def file_key(data: dict) -> tuple[str, str] | None:
    """The stored recipe a verified file compares with, or None if it doesn't say."""
    target = data.get("compare_with") if isinstance(data.get("compare_with"), dict) else data
    url = target.get("reel_url")
    if not isinstance(url, str) or not url.strip():
        return None
    return normalize_reel_url(url), normalize_title(target.get("title"))


def read_file(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise AccuracyError(f"not valid JSON at line {e.lineno}, column {e.colno}: {e.msg}") from None
    if not isinstance(data, dict):
        raise AccuracyError(f"holds a {type(data).__name__}, not one recipe object")
    return data


def existing_keys(folder: Path) -> set[tuple[str, str]]:
    keys = set()
    for path in folder.glob("*.json"):
        try:
            key = file_key(read_file(path))
        except AccuracyError:
            continue
        if key:
            keys.add(key)
    return keys


def init_files(session: Session, folder: Path, ids: list[int] | None) -> tuple[list[Path], list[str]]:
    """Write a copy of each recipe's Muse record to correct by hand. Returns (written, skipped reasons)."""
    if ids is None:
        rows = list(session.scalars(select(models.Recipe).order_by(models.Recipe.id)))
    else:
        rows = []
        for recipe_id in ids:
            row = session.get(models.Recipe, recipe_id)
            if row is None:
                raise AccuracyError(f"no recipe {recipe_id}")
            rows.append(row)
    folder.mkdir(parents=True, exist_ok=True)
    done = existing_keys(folder)
    written, skipped = [], []
    for row in rows:
        if stored_key(row) in done:
            skipped.append(f"recipe {row.id} ({row.title or 'no title'}) already has a file")
            continue
        path = folder / f"{row.id:03d}-{slug(row.title)}.json"
        if path.exists():  # even one that no longer reads: it holds your edits
            skipped.append(f"recipe {row.id} ({row.title or 'no title'}) already has a file, {path.name}")
            continue
        record = json.loads(row.raw_json)
        data = {"verified": False, "compare_with": {"reel_url": row.reel.url, "title": row.title}, **record}
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        done.add(stored_key(row))
        written.append(path)
    return written, skipped


class Report:
    def __init__(self):
        self.scores: list[tuple[Path, int, RecipeScore]] = []
        self.unverified: list[Path] = []
        self.problems: list[tuple[Path, str]] = []


def build_report(session: Session, folder: Path) -> Report:
    report = Report()
    for path in sorted(folder.glob("*.json")):
        try:
            data = read_file(path)
            if data.get("verified") is not True:
                report.unverified.append(path)
                continue
            key = file_key(data)
            if key is None:
                raise AccuracyError("has no reel_url, so it can't be matched to a stored recipe")
            row = session.scalar(
                select(models.Recipe)
                .join(models.Reel)
                .where(models.Reel.url == key[0], models.Recipe.title_normalized == key[1])
            )
            if row is None:
                raise AccuracyError(f"no stored recipe from {key[0]} titled {key[1]!r}")
            fields = {k: v for k, v in data.items() if k not in ("verified", "compare_with")}
            truth = Recipe.model_validate({**fields, "reel_url": key[0]})  # the reel isn't scored
            muse = Recipe.model_validate(json.loads(row.raw_json))
        except AccuracyError as e:
            report.problems.append((path, str(e)))
            continue
        except ValidationError as e:
            report.problems.append((path, f"can't be read as a recipe: {e.errors()[0]['msg']}"))
            continue
        report.scores.append((path, row.id, score_recipe(muse, truth)))
    return report


def percent(value: float | None) -> str:
    return "–" if value is None else f"{value:.0%}"


def table(scores: list[RecipeScore]) -> list[str]:
    counts = total(scores)
    lines = [f"  {'':<20}" + "".join(f"{v:>10}" for v in VERDICTS) + f"{'accuracy':>10}"]
    for category in CATEGORIES:
        c = counts[category]
        lines.append(f"  {category.capitalize():<20}" + "".join(f"{c[v]:>10}" for v in VERDICTS) + f"{percent(accuracy(c)):>10}")
    return lines


def show_amount(a) -> str:
    return "nothing" if a.text is None else repr(a.text)


def show_ingredient(i) -> str:
    return " ".join(str(x) for x in (i.quantity.text, i.unit, i.item) if x)


def details(score: RecipeScore) -> list[str]:
    """What Muse got wrong in one recipe."""
    out = []
    for r in score.ingredients:
        if r.truth is None:
            out.append(f"invented ingredient: {show_ingredient(r.muse)}")
        elif r.muse is None:
            out.append(f"missed ingredient: {show_ingredient(r.truth)}")
        else:
            if r.quantity not in (None, "correct"):
                out.append(f"{r.truth.item}: quantity {r.quantity}, Muse {show_amount(r.muse.quantity)}, reel {show_amount(r.truth.quantity)}")
            if r.unit not in (None, "correct"):
                out.append(f"{r.truth.item}: unit {r.unit}, Muse {r.muse.unit or 'nothing'!r}, reel {r.truth.unit or 'nothing'!r}")
    for s in score.steps:
        if s.verdict == "missed":
            out.append(f"missed step: {s.truth}")
        elif s.verdict == "invented":
            out.append(f"invented step: {s.muse}")
        elif s.verdict == "wrong":
            out.append(f"step with wrong numbers: Muse {s.muse!r}, reel {s.truth!r}")
    for name in FIELDS:
        if name in score.fields and score.fields[name][0] != "correct":
            v, m, t = score.fields[name]
            out.append(f"{name}: {v}, Muse {show_amount(m)}, reel {show_amount(t)}")
    return out


def format_report(report: Report, folder: Path) -> str:
    scores = [s for _, _, s in report.scores]
    lines = [
        f"Accuracy check: {len(scores)} verified recipe(s) in {folder}"
        + (f", {len(report.unverified)} not verified yet" if report.unverified else "")
    ]
    if report.problems:
        lines += ["", "Files that couldn't be scored:"]
        lines += [f"  {p.name}\n      {reason}" for p, reason in report.problems]
    if not scores:
        lines += ["", 'Nothing to score yet. Correct a file against its reel, then set "verified": true.']
        return "\n".join(lines)

    lines += ["", *table(scores)]
    sources = sorted({s.source or "not given" for s in scores})
    if len(sources) > 1:
        for source in sources:
            group = [s for s in scores if (s.source or "not given") == source]
            counts = total(group)
            parts = ", ".join(f"{c} {percent(accuracy(counts[c]))}" for c in CATEGORIES)
            lines.append(f"\n  Muse source {source!r} ({len(group)} recipe(s)): {parts}")

    lines += ["", "By recipe:"]
    for path, recipe_id, s in report.scores:
        counts = s.tally()
        right = sum(c["correct"] for c in counts.values())
        scored = sum(sum(c.values()) for c in counts.values())
        lines.append(f"  {recipe_id:>4}  {s.title or '(no title)'}: {right} of {scored} values correct  ({path.name})")
        lines += [f"        {d}" for d in details(s)]
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.accuracy", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("init", "report"))
    parser.add_argument("ids", nargs="*", type=int, help="recipe ids (for init)")
    parser.add_argument("--all", action="store_true", help="init: every recipe without a file yet")
    parser.add_argument("--db", default=DB_PATH, help=f"SQLite file (default: {DB_PATH})")
    parser.add_argument("--dir", default=VERIFIED_DIR, type=Path, help=f"verified recipes (default: {VERIFIED_DIR})")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    if args.action == "init" and not (args.ids or args.all):
        parser.error("init needs recipe ids or --all")
    if args.action == "report" and (args.ids or args.all):
        parser.error("report takes no recipe ids")

    engine = make_engine(args.db)
    try:
        with Session(engine) as session:
            if args.action == "init":
                try:
                    written, skipped = init_files(session, args.dir, None if args.all else args.ids)
                except AccuracyError as e:
                    print(f"Nothing written: {e}")
                    return 1
                print(f"Wrote {len(written)} file(s) to {args.dir} to check against their reels:")
                print("\n".join(f"  {p.name}" for p in written) or "  (none)")
                if skipped:
                    print("Skipped:\n" + "\n".join(f"  {s}" for s in skipped))
                print('Correct each one against its reel, then set "verified": true. Help: python -m app.accuracy -h')
                return 0
            if not args.dir.is_dir():
                print(f"No verified recipes yet: {args.dir} doesn't exist. Start with: python -m app.accuracy init --all")
                return 1
            report = build_report(session, args.dir)
            print(format_report(report, args.dir))
            return 1 if report.problems else 0
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
