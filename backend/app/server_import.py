"""Import exports on the hosted machine, straight into its live database. Run by `app.publish`
over fly ssh; not meant to be run by hand.

    python -m app.server_import DIR

Backs up the database first (the last 5 backups are kept, in backups/ beside it), imports every
DIR/*.json in one transaction, prints what happened, and removes DIR, whatever the outcome. A file
that isn't valid JSON stops the import and nothing is written.
"""

import shutil
import sys
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import DB_PATH
from app.db import make_engine
from app.importer.parse import EXPORT_GLOB, ExportParseError
from app.importer.run import database_totals, format_summary, import_files
from app.snapshot import snapshot

KEEP_BACKUPS = 5


def backup_database(db: Path, backups: Path) -> Path:
    """A consistent copy of `db` in `backups`, before an import; only the last KEEP_BACKUPS stay."""
    backups.mkdir(parents=True, exist_ok=True)
    backup = backups / f"before-import-{datetime.now():%Y%m%d-%H%M%S-%f}.db"
    snapshot(db, backup)
    for old in sorted(backups.glob("before-import-*.db"))[:-KEEP_BACKUPS]:
        old.unlink()
    return backup


def run(db: Path, incoming: Path, backups: Path) -> str:
    files = sorted(incoming.glob(EXPORT_GLOB))
    if not files:
        raise ExportParseError(f"no export files in {incoming}")
    backup = backup_database(db, backups)
    engine = make_engine(db)
    try:
        with Session(engine) as session, session.begin():
            summary = import_files(session, files)
        with Session(engine) as session:
            totals = database_totals(session)
    finally:
        engine.dispose()
    return f"{format_summary(summary, totals)}\nThe database as it was before is in {backup}."


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print(__doc__)
        return 2
    incoming = Path(args[0])
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        print(run(DB_PATH, incoming, DB_PATH.parent / "backups"))
        return 0
    except ExportParseError as e:
        print(f"PARSE ERROR {e}\nNothing was imported.")
        return 1
    finally:
        shutil.rmtree(incoming, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
