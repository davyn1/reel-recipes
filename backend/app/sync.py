"""Move the database between this PC and the hosted app on Fly.io, without losing decisions.

    python -m app.sync pull     # hosted copy -> data/reel-recipes.db (yours is backed up first)
    python -m app.sync push     # data/reel-recipes.db -> hosted copy, then restart the app
    python -m app.sync status   # what pull and push would do

The hosted copy is the main one: approvals made on your phone live there. To add a new export:
pull, import, push. Push refuses if the hosted copy changed since your last pull (you approved
something on your phone meanwhile), so it never overwrites decisions you haven't got; pull again,
re-import, then push. Pull refuses if your copy has changes you haven't pushed (a new import).
Its state is in data/sync/state.json.
--force overrides either check. Every pull and push first keeps the copy it replaces in
data/backups/.

Needs flyctl, logged in (`fly auth login`). The app's name is read from fly.toml.
"""

import argparse
import hashlib
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import tomllib
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Protocol

from app.config import DB_PATH, PROJECT_DIR

REMOTE_DB = "/data/reel-recipes.db"
REMOTE_SNAPSHOT = "/data/download.db"
REMOTE_UPLOAD = "/data/upload.db"


class SyncError(Exception):
    """Refused or failed, with a message saying what to do."""


def fingerprint(db: Path) -> str:
    """What a database holds, not its bytes: every table's row count, and every recipe's review
    decision and when it was made. Two copies with the same decisions and imports match even
    if SQLite laid their pages out differently."""
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        counts = {t: con.execute(f'SELECT count(*) FROM "{t}"').fetchone()[0] for t in tables}
        decisions = con.execute("SELECT id, review_status, reviewed_at FROM recipes ORDER BY id").fetchall() if "recipes" in tables else []
        versions = con.execute("SELECT version_num FROM alembic_version").fetchall() if "alembic_version" in tables else []
    finally:
        con.close()
    data = json.dumps({"counts": counts, "decisions": decisions, "versions": versions}, default=str)
    return hashlib.sha256(data.encode()).hexdigest()


class Remote(Protocol):
    def download(self, dest: Path) -> None: ...
    def upload(self, source: Path) -> None: ...


@dataclass
class FlyRemote:
    """The hosted app, through flyctl: ssh to take a snapshot or swap the file in, sftp to copy."""

    app: str
    fly: str = "fly"

    def _run(self, *args: str) -> str:
        try:
            done = subprocess.run([self.fly, *args, "--app", self.app], capture_output=True, text=True, timeout=300)
        except FileNotFoundError:
            raise SyncError("flyctl isn't installed or isn't on PATH: https://fly.io/docs/flyctl/install/") from None
        if done.returncode != 0:
            raise SyncError(f"`fly {' '.join(args)}` failed:\n{(done.stderr or done.stdout).strip()}")
        return done.stdout

    def _wake(self) -> None:
        """The machine sleeps when idle and ssh doesn't wake it; a request to the health check does."""
        url = f"https://{self.app}.fly.dev/api/health"
        for _ in range(10):
            try:
                with urllib.request.urlopen(url, timeout=15):
                    return
            except OSError:
                time.sleep(2)
        raise SyncError(f"The hosted app didn't wake up ({url}). Check `fly status --app {self.app}`.")

    def download(self, dest: Path) -> None:
        self._wake()
        self._run("ssh", "console", "-C", f"python -m app.snapshot {REMOTE_SNAPSHOT}")
        self._run("ssh", "sftp", "get", REMOTE_SNAPSHOT, str(dest))
        self._run("ssh", "console", "-C", f"rm -f {REMOTE_SNAPSHOT}")

    def upload(self, source: Path) -> None:
        self._wake()
        self._run("ssh", "console", "-C", f"rm -f {REMOTE_UPLOAD}")
        self._run("ssh", "sftp", "put", str(source), REMOTE_UPLOAD)
        self._run("ssh", "console", "-C", f"mv {REMOTE_UPLOAD} {REMOTE_DB}")
        self._run("apps", "restart", self.app)


@dataclass
class Sync:
    local: Path
    remote: Remote
    state_file: Path
    backups: Path

    def _state(self) -> dict | None:
        return json.loads(self.state_file.read_text()) if self.state_file.exists() else None

    def _save(self, fp: str) -> None:
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        self.state_file.write_text(json.dumps({"hosted": fp, "local": fp, "at": datetime.now().isoformat(timespec="seconds")}))

    def _backup(self, db: Path, label: str) -> Path:
        self.backups.mkdir(parents=True, exist_ok=True)
        copy = self.backups / f"{label}-{datetime.now():%Y%m%d-%H%M%S}.db"
        shutil.copy2(db, copy)
        return copy

    def _download(self, tmp: Path) -> Path:
        dest = tmp / "hosted.db"
        self.remote.download(dest)
        if not dest.exists():
            raise SyncError("The download produced no file.")
        return dest

    def local_changed(self) -> bool:
        state = self._state()
        return bool(self.local.exists() and state and fingerprint(self.local) != state["local"])

    def pull(self, force: bool = False) -> str:
        if self.local_changed() and not force:
            raise SyncError(
                f"{self.local} has changes you haven't pushed (a new import?). Push them first, "
                "or pull --force to replace them (your copy is backed up either way)."
            )
        with tempfile.TemporaryDirectory() as tmp:
            hosted = self._download(Path(tmp))
            saved = self._backup(self.local, "local") if self.local.exists() else None
            self.local.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(hosted, self.local)
        self._save(fingerprint(self.local))
        return f"Pulled the hosted copy into {self.local}." + (f" Your previous copy is in {saved}." if saved else "")

    def push(self, force: bool = False) -> str:
        state = self._state()
        if not self.local.exists():
            raise SyncError(f"There's no {self.local} to push.")
        if state is None and not force:
            raise SyncError("Pull first, so push can tell whether the hosted copy changed since.")
        if state and fingerprint(self.local) == state["local"] and not force:
            return "Nothing to push: your copy hasn't changed since the last pull or push."
        with tempfile.TemporaryDirectory() as tmp:
            hosted = self._download(Path(tmp))
            saved = self._backup(hosted, "hosted")
            if state and fingerprint(hosted) != state["hosted"] and not force:
                raise SyncError(
                    "The hosted copy changed since your last pull (decisions made on your phone?), "
                    "so pushing would lose them. Pull again (pull --force keeps a backup of your "
                    f"copy), re-run the import, then push. The hosted copy is saved in {saved}."
                )
        self.remote.upload(self.local)
        self._save(fingerprint(self.local))
        return f"Pushed {self.local} to the hosted app and restarted it. The copy it replaced is in {saved}."

    def status(self) -> str:
        state = self._state()
        if state is None:
            return "Never synced from this PC: run pull first."
        local = "has changes to push" if self.local_changed() else "matches the last sync"
        return f"Last pull or push: {state['at']}. Your copy {local}. (Push checks the hosted copy itself.)"


def default_paths(data: Path | None = None) -> tuple[Path, Path]:
    """Where sync keeps its state and backups: in subfolders of data/, never data/ itself, where
    every *.json is read as a Muse export. A state file from before this move is moved over."""
    data = data or Path(DB_PATH).parent
    state = data / "sync" / "state.json"
    old = data / "sync.json"
    if old.exists() and not state.exists():
        state.parent.mkdir(parents=True, exist_ok=True)
        old.replace(state)
    return state, data / "backups"


def app_name(fly_toml: Path = PROJECT_DIR / "fly.toml") -> str:
    return tomllib.loads(fly_toml.read_text(encoding="utf-8"))["app"]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["pull", "push", "status"])
    parser.add_argument("--force", action="store_true", help="skip the check that stops you losing changes (backups are still kept)")
    parser.add_argument("--app", default=None, help="Fly app (default: from fly.toml)")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    state, backups = default_paths()
    sync = Sync(Path(DB_PATH), FlyRemote(args.app or app_name()), state, backups)
    try:
        print(getattr(sync, args.action)(**({"force": args.force} if args.action != "status" else {})))
    except SyncError as e:
        print(f"Stopped: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
