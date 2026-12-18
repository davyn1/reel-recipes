"""Publish new Muse exports to the hosted app in one step: check, preview, back up, import, refresh.

    python -m app.publish [FILE ...] [--dry-run] [--app NAME]

With no file, every data/*.json. In order:

1. Validate the files here. A file that isn't valid JSON stops everything; nothing is sent.
2. Preview: import into a fresh copy of the hosted database (thrown away after) and print what
   would be added, flagged for review, rejected or skipped as already there. If nothing is new,
   stop. --dry-run stops here too.
3. On the server: back up the live database, then import there, in one transaction. Decisions
   made on the phone stay, because nothing is copied back over the hosted database.
4. Refresh data/reel-recipes.db from the hosted copy (as `app.sync pull`), unless it has changes
   of its own you haven't pushed.

Your exports go to the server over fly ssh only; they never go through GitHub. Needs flyctl,
logged in. The app's name is read from fly.toml.
"""

import argparse
import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from sqlalchemy.orm import Session

from app.config import DB_PATH
from app.db import make_engine
from app.importer.parse import EXPORT_GLOB, ExportParseError, find_export_files, load_file
from app.importer.run import ImportSummary, database_totals, format_summary, import_files
from app.sync import FlyRemote, Sync, SyncError, app_name, default_paths

REMOTE_INCOMING = "/data/incoming"


class Server(Protocol):
    def download(self, dest: Path) -> None: ...
    def import_exports(self, files: list[Path]) -> str: ...


@dataclass
class FlyServer(FlyRemote):
    def import_exports(self, files: list[Path]) -> str:
        self._wake()
        self._run("ssh", "console", "-C", f"rm -rf {REMOTE_INCOMING}")
        self._run("ssh", "console", "-C", f"mkdir -p {REMOTE_INCOMING}")
        for f in files:
            self._run("ssh", "sftp", "put", str(f), f"{REMOTE_INCOMING}/{f.name}")
        return self._run("ssh", "console", "-C", f"python -m app.server_import {REMOTE_INCOMING}")


def preview(server: Server, files: list[Path]) -> tuple[ImportSummary, str]:
    """What importing `files` would do to the hosted database right now, on a throwaway copy."""
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "hosted.db"
        server.download(copy)
        engine = make_engine(copy)
        try:
            with Session(engine) as session, session.begin():
                summary = import_files(session, files)
            with Session(engine) as session:
                totals = database_totals(session)
        finally:
            engine.dispose()
    return summary, format_summary(summary, totals)


def publish(files: list[Path], server: Server, sync: Sync | None, dry_run: bool = False) -> tuple[int, str]:
    if not files:
        return 1, f"No export files found (looked for data/{EXPORT_GLOB})."
    names = [f.name for f in files]
    if len(set(names)) != len(names):
        return 1, "Two of the files have the same name; rename one, since the name is stored with each recipe."
    try:
        for f in files:
            load_file(f)
    except ExportParseError as e:
        return 1, f"PARSE ERROR {e}\nNothing was sent to the hosted app."

    summary, text = preview(server, files)
    out = [f"Preview against the hosted app ({len(files)} file(s)):", text]
    if not summary.imported and not summary.flagged:
        return 0, "\n".join(out + ["", "Nothing new: every recipe is already in the hosted app. Nothing was sent."])
    if dry_run:
        return 0, "\n".join(out + ["", "Dry run: nothing was sent."])

    out += ["", "Importing on the hosted app:", server.import_exports(files).rstrip()]
    if sync is not None:
        try:
            out += ["", sync.pull()]
        except SyncError as e:
            out += ["", f"Your local copy wasn't refreshed: {e}"]
    return 0, "\n".join(out)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="*", help=f"export files (default: every data/{EXPORT_GLOB})")
    parser.add_argument("--dry-run", action="store_true", help="check and preview only; send nothing")
    parser.add_argument("--app", default=None, help="Fly app (default: from fly.toml)")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    files = [Path(f) for f in args.files] if args.files else find_export_files()
    server = FlyServer(args.app or app_name())
    state, backups = default_paths()
    sync = Sync(Path(DB_PATH), server, state, backups)
    try:
        code, text = publish(files, server, sync, dry_run=args.dry_run)
    except SyncError as e:
        code, text = 1, f"Stopped: {e}"
    print(text)
    return code


if __name__ == "__main__":
    sys.exit(main())
