"""Syncing the database with the hosted app: never losing a decision on either side."""

import shutil
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.db import make_engine
from app.importer.run import import_files
from app.snapshot import snapshot
from app.importer.parse import EXPORT_GLOB
from app.sync import Sync, SyncError, default_paths, fingerprint

SAMPLE = Path(__file__).parent / "fixtures" / "sample_export.json"


class FakeRemote:
    """The hosted app as a file in a folder: download snapshots it, upload replaces it."""

    def __init__(self, path: Path):
        self.path = path
        self.uploads = 0

    def download(self, dest: Path) -> None:
        snapshot(self.path, dest)

    def upload(self, source: Path) -> None:
        shutil.copy2(source, self.path)
        self.uploads += 1


def make_db(path: Path) -> Path:
    engine = make_engine(path)
    with Session(engine) as session, session.begin():
        import_files(session, [SAMPLE])
    engine.dispose()
    return path


def decide(db: Path, status: str) -> None:
    """Like approving on the phone (or locally): the first pending recipe gets `status`."""
    engine = make_engine(db)
    with Session(engine) as session, session.begin():
        recipe = session.scalars(select(models.Recipe).where(models.Recipe.review_status == "pending")).first()
        recipe.review_status = status
        recipe.reviewed_at = models.utcnow()
    engine.dispose()


def add_recipe(db: Path, tmp_path: Path) -> None:
    """Like importing a new export locally."""
    export = tmp_path / "new.json"
    export.write_text('[{"reel_url": "https://www.instagram.com/reel/NEW1/", "title": "New Dish", "steps": ["Cook."], '
                      '"ingredients": [{"item": "rice", "quantity": "1", "unit": "cup"}]}]', encoding="utf-8")
    engine = make_engine(db)
    with Session(engine) as session, session.begin():
        import_files(session, [export])
    engine.dispose()


def titles(db: Path) -> set[str]:
    engine = make_engine(db)
    with Session(engine) as session:
        found = set(session.scalars(select(models.Recipe.title)))
    engine.dispose()
    return found


@pytest.fixture
def setup(tmp_path):
    hosted = make_db(tmp_path / "server" / "reel-recipes.db")
    local = tmp_path / "data" / "reel-recipes.db"
    remote = FakeRemote(hosted)
    sync = Sync(local, remote, tmp_path / "data" / "sync.json", tmp_path / "data" / "backups")
    return sync, hosted, local, remote


def test_pull_then_import_then_push_reaches_the_hosted_copy(setup, tmp_path):
    sync, hosted, local, remote = setup
    decide(hosted, "approved")  # a decision made on the phone
    sync.pull()
    assert fingerprint(local) == fingerprint(hosted)
    add_recipe(local, tmp_path)
    assert "Pushed" in sync.push()
    assert "New Dish" in titles(hosted)
    assert fingerprint(hosted) == fingerprint(local)
    assert list((tmp_path / "data" / "backups").glob("hosted-*.db"))  # what it replaced


def test_push_refuses_when_the_phone_decided_something_since_the_pull(setup, tmp_path):
    sync, hosted, local, remote = setup
    sync.pull()
    add_recipe(local, tmp_path)
    decide(hosted, "rejected")  # meanwhile, on the phone
    before = fingerprint(hosted)
    with pytest.raises(SyncError, match="changed since your last pull"):
        sync.push()
    assert fingerprint(hosted) == before and remote.uploads == 0
    # The way out: pull again (keeping a backup of the import), re-import, push
    sync.pull(force=True)
    add_recipe(local, tmp_path)
    sync.push()
    assert "New Dish" in titles(hosted)
    with Session(make_engine(hosted)) as session:
        assert session.scalar(select(models.Recipe).where(models.Recipe.review_status == "rejected")) is not None


def test_pull_refuses_to_drop_an_import_you_havent_pushed(setup, tmp_path):
    sync, hosted, local, remote = setup
    sync.pull()
    add_recipe(local, tmp_path)
    with pytest.raises(SyncError, match="haven't pushed"):
        sync.pull()
    assert "New Dish" in titles(local)
    sync.pull(force=True)  # replaces it, but keeps a backup
    assert "New Dish" not in titles(local)
    backups = list((tmp_path / "data" / "backups").glob("local-*.db"))
    assert any("New Dish" in titles(b) for b in backups)


def test_push_needs_a_pull_first_and_skips_when_nothing_changed(setup, tmp_path):
    sync, hosted, local, remote = setup
    make_db(local)
    with pytest.raises(SyncError, match="Pull first"):
        sync.push()
    sync.pull()
    assert sync.push().startswith("Nothing to push") and remote.uploads == 0


def test_first_pull_keeps_the_copy_it_replaces(setup, tmp_path):
    sync, hosted, local, remote = setup
    make_db(local)
    add_recipe(local, tmp_path)
    sync.pull()
    assert "New Dish" not in titles(local)
    assert any("New Dish" in titles(b) for b in (tmp_path / "data" / "backups").glob("local-*.db"))


def test_fingerprint_follows_content_not_bytes(tmp_path):
    a = make_db(tmp_path / "a.db")
    snapshot(a, tmp_path / "b.db")
    assert fingerprint(a) == fingerprint(tmp_path / "b.db")
    decide(a, "approved")
    assert fingerprint(a) != fingerprint(tmp_path / "b.db")


def test_sync_state_never_sits_where_exports_are_read(tmp_path):
    # data/*.json are all read as Muse exports: a state file there broke every plain import
    (tmp_path / "sync.json").write_text('{"hosted": "x", "local": "x", "at": "then"}')
    state, backups = default_paths(tmp_path)
    assert state.read_text().startswith('{"hosted"')  # an older state file is moved, not lost
    assert list(tmp_path.glob(EXPORT_GLOB)) == []
    assert state.parent != tmp_path and backups.parent == tmp_path
