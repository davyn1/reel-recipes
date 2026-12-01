"""Check Muse exports without importing: counts, rejected records, duplicates and flags.
Writes nothing.

    python -m app.importer.check [file] [--flag FLAG] [--each]

--each lists every record in file order with what an import would do with it.
"""

import argparse
import sys
from collections import Counter, defaultdict

from app.importer.flags import FLAG_DESCRIPTIONS, REVIEW_FLAGS, classify, is_unquantified
from app.importer.parse import EXPORT_GLOB, ExportParseError, ParsedRecord, find_export_files, load_file


def _line(r: ParsedRecord) -> str:
    return f"  {r.source_file}#{r.index}  {(r.recipe.title or '(no title)')[:40]:40}  {r.recipe.reel_url}"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", nargs="?", help=f"one export file (default: every data/{EXPORT_GLOB})")
    parser.add_argument("--flag", choices=sorted(FLAG_DESCRIPTIONS), help="only list recipes with this flag")
    parser.add_argument("--each", action="store_true", help="list every record with what an import would do")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows consoles default to cp1252

    files = find_export_files(args.file)
    if not files:
        print(f"No export files found (looked for data/{EXPORT_GLOB}).")
        return 1

    records: list[ParsedRecord] = []
    rejected: list[str] = []
    outcomes: dict[tuple[int, int], list[str]] = {}  # (file position, index) -> lines, for --each
    for position, path in enumerate(files):
        try:
            parsed = load_file(path)
        except ExportParseError as e:
            print(f"PARSE ERROR {e}")
            return 1
        records += parsed.records
        rejected += [f"  {path.name}#{index}: {reason}" for index, reason in parsed.rejected]
        for index, reason in parsed.rejected:
            outcomes[(position, index)] = [f"{path.name}#{index}  REJECTED: {reason}"]
    position_of = {path.name: position for position, path in enumerate(files)}

    seen: dict[tuple[str, str], ParsedRecord] = {}
    duplicates: list[tuple[ParsedRecord, ParsedRecord]] = []
    by_flag: dict[str, list[ParsedRecord]] = defaultdict(list)
    status: Counter = Counter()
    for r in records:
        key = r.recipe.dedupe_key
        where = (position_of[r.source_file], r.index)
        name = f"{r.source_file}#{r.index}  {r.recipe.title or '(no title)'}"
        if key in seen:
            duplicates.append((r, seen[key]))
            outcomes[where] = [f"{name}", f"    DUPLICATE of #{seen[key].index} in {seen[key].source_file}: not imported"]
            continue
        seen[key] = r
        c = classify(r.recipe)
        status[c.status] += 1
        for flag in c.flags:
            by_flag[flag].append(r)
        ingredients = r.recipe.ingredients
        missing = sum(is_unquantified(i) for i in ingredients)
        lines = [name]
        if c.status == "ok":
            lines.append("    IMPORTED")
        else:
            lines.append(f"    NEEDS REVIEW: {c.review_reason}")
        lines.append(f"    {missing} of {len(ingredients)} ingredients lack an excused quantity")
        info = [f for f in c.flags if f not in REVIEW_FLAGS]
        if info:
            lines.append(f"    info: {', '.join(info)}")
        outcomes[where] = lines

    print(f"{len(records) + len(rejected)} records in {len(files)} file(s)")
    print(f"  ok:           {status['ok']}")
    print(f"  needs review: {status['needs_review']}")
    print(f"  rejected:     {len(rejected)}")
    print(f"  duplicates:   {len(duplicates)} (same reel and title; an import keeps the first)\n")

    if args.each:
        for where in sorted(outcomes):
            print("\n".join(outcomes[where]))
        return 0

    if not args.flag:
        if rejected:
            print("Rejected:")
            print("\n".join(rejected) + "\n")
        if duplicates:
            print("Duplicates:")
            for dup, first in duplicates:
                print(f"{_line(dup)}  (same as #{first.index} in {first.source_file})")
            print()

    flags = [args.flag] if args.flag else [f for f in FLAG_DESCRIPTIONS if f in by_flag]
    for flag in flags:
        found = by_flag.get(flag, [])
        kind = "review" if flag in REVIEW_FLAGS else "info"
        print(f"{flag} [{kind}] ({len(found)}): {FLAG_DESCRIPTIONS[flag]}")
        for r in found:
            print(_line(r))
        print()
    if not args.flag and not by_flag:
        print("No flags.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
