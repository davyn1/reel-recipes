"""Copy the database to another file safely while the app may be writing to it.

    python -m app.snapshot DEST

Uses SQLite's backup API, so the copy is consistent even mid-request, unlike copying the file.
`app.sync pull` runs this on the hosted machine before downloading the copy.
"""

import sqlite3
import sys
from pathlib import Path

from app.config import DB_PATH


def snapshot(source: Path, dest: Path) -> None:
    dest.unlink(missing_ok=True)
    src = sqlite3.connect(f"file:{source}?mode=ro", uri=True)
    out = sqlite3.connect(dest)
    try:
        src.backup(out)
    finally:
        out.close()
        src.close()


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print(__doc__)
        return 2
    snapshot(DB_PATH, Path(args[0]))
    print(f"Copied {DB_PATH} to {args[0]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
