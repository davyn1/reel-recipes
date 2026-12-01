"""Check Muse exports without importing: counts, rejected records, duplicates and flags.
Writes nothing.

    python -m app.importer.check [file] [--flag FLAG]
"""

import argparse
import sys
from collections import Counter, defaultdict

from app.importer.flags import FLAG_DESCRIPTIONS, REVIEW_FLAGS, classify
from app.importer.parse import EXPORT_GLOB, ExportParseError, ParsedRecord, find_export_files, load_file


def _line(r: ParsedRecord) -> str:
    return f"  {r.source_file}#{r.index}  {(r.recipe.title or '(no title)')[:40]:40}  {r.recipe.reel_url}"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", nargs="?", help=f"one export file (default: every data/{EXPORT_GLOB})")
    parser.add_argument("--flag", choices=sorted(FLAG_DESCRIPTIONS), help="only list recipes with this flag")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows consoles default to cp1252

    files = find_export_files(args.file)
    if not files:
        print(f"No export files found (looked for data/{EXPORT_GLOB}).")
        return 1

    records: list[ParsedRecord] = []
    rejected: list[str] = []
    for path in files:
        try:
            parsed = load_file(path)
        except ExportParseError as e:
            print(f"PARSE ERROR {e}")
            return 1
        records += parsed.records
        rejected += [f"  {path.name}#{index}: {reason}" for index, reason in parsed.rejected]

    seen: dict[tuple[str, str], ParsedRecord] = {}
    duplicates: list[tuple[ParsedRecord, ParsedRecord]] = []
    by_flag: dict[str, list[ParsedRecord]] = defaultdict(list)
    status: Counter = Counter()
    for r in records:
        key = r.recipe.dedupe_key
        if key in seen:
            duplicates.append((r, seen[key]))
            continue
        seen[key] = r
        c = classify(r.recipe)
        status[c.status] += 1
        for flag in c.flags:
            by_flag[flag].append(r)

    print(f"{len(records) + len(rejected)} records in {len(files)} file(s)")
    print(f"  ok:           {status['ok']}")
    print(f"  needs review: {status['needs_review']}")
    print(f"  rejected:     {len(rejected)}")
    print(f"  duplicates:   {len(duplicates)} (same reel and title; an import keeps the first)\n")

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
