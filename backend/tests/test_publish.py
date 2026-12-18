"""Publishing exports to the hosted app: validate, preview, back up, import on the server, refresh."""

import shutil
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.db import make_engine
from app.importer.run import import_files
from app.publish import publish
from app.server_import import KEEP_BACKUPS, main as server_main, run as server_run
from app.snapshot import snapshot
from app.sync import Sync, fingerprint

SAMPLE = Path(__file__).parent / "fixtures" / "sample_export.json"


class FakeServer:
    """The hosted machine as a folder: its database, its backups, and app.server_import."""

    def __init__(self, root: Path):
        self.root = root
        self.db = root / "reel-recipes.db"
        self.backups = root / "backups"
        self.imports = 0

    def download(self, dest: Path) -> None:
        snapshot(self.db, dest)

    def upload(self, source: Path) -> None:
        shutil.copy2(source, self.db)

    def import_exports(self, files: list[Path]) -> str:
        incoming = self.root / "incoming"
        incoming.mkdir()
        for f in files:
            shutil.copy2(f, incoming / f.name)
        self.imports += 1
        try:
            return server_run(self.db, incoming, self.backups)
        finally:
            shutil.rmtree(incoming)


def export(tmp_path: Path, name: str, *titles: str) -> Path:
    path = tmp_path / "exports" / name
    path.parent.mkdir(exist_ok=True)
    records = ",".join(
        f'{{"reel_url": "https://www.instagram.com/reel/{t.replace(" ", "")}/", "title": "{t}", '
        '"steps": ["Cook."], "ingredients": [{"item": "rice", "quantity": "1", "unit": "cup"}]}'
        for t in titles
    )
    path.write_text(f"[{records}]", encoding="utf-8")
    return path


def query(db: Path, stmt):
    engine = make_engine(db)
    with Session(engine) as session:
        found = list(session.scalars(stmt))
    engine.dispose()
    return found


def titles(db: Path) -> set[str]:
    return set(query(db, select(models.Recipe.title)))


@pytest.fixture
def setup(tmp_path):
    server = FakeServer(tmp_path / "server")
    server.root.mkdir()
    engine = make_engine(server.db)
    with Session(engine) as session, session.begin():
        import_files(session, [SAMPLE])
    engine.dispose()
    local = tmp_path / "data" / "reel-recipes.db"
    sync = Sync(local, server, tmp_path / "data" / "sync" / "state.json", tmp_path / "data" / "backups")
    return server, sync, local


def test_publish_imports_on_the_server_keeps_a_backup_and_refreshes_the_local_copy(setup, tmp_path):
    server, sync, local = setup
    code, text = publish([export(tmp_path, "new.json", "Miso Soup", "Fried Rice")], server, sync)
    assert code == 0, text
    assert {"Miso Soup", "Fried Rice"} <= titles(server.db)
    assert "imported:             2" in text
    assert len(list(server.backups.glob("before-import-*.db"))) == 1
    assert fingerprint(local) == fingerprint(server.db)  # pulled afterwards


def test_a_decision_made_on_the_phone_survives_a_publish(setup, tmp_path):
    server, sync, local = setup
    engine = make_engine(server.db)
    with Session(engine) as session, session.begin():
        pending = session.scalars(select(models.Recipe).where(models.Recipe.review_status == "pending")).first()
        pending.review_status, pending.reviewed_at, decided = "approved", models.utcnow(), pending.id
    engine.dispose()
    publish([export(tmp_path, "new.json", "Miso Soup")], server, sync)
    assert query(server.db, select(models.Recipe.review_status).where(models.Recipe.id == decided)) == ["approved"]


def test_dry_run_previews_and_sends_nothing(setup, tmp_path):
    server, sync, local = setup
    before = fingerprint(server.db)
    code, text = publish([export(tmp_path, "new.json", "Miso Soup")], server, sync, dry_run=True)
    assert code == 0 and "imported:             1" in text and "Dry run" in text
    assert fingerprint(server.db) == before and server.imports == 0 and not local.exists()


def test_nothing_new_sends_nothing(setup):
    server, sync, local = setup
    code, text = publish([SAMPLE], server, sync)  # already imported on the server
    assert code == 0 and "Nothing new" in text and server.imports == 0


def test_a_broken_file_stops_everything_before_anything_is_sent(setup, tmp_path):
    server, sync, local = setup
    broken = tmp_path / "exports" / "broken.json"
    broken.parent.mkdir(exist_ok=True)
    broken.write_text('[{"reel_url": "x",', encoding="utf-8")
    good = export(tmp_path, "good.json", "Miso Soup")
    code, text = publish([good, broken], server, sync)
    assert code == 1 and "PARSE ERROR" in text and "Nothing was sent" in text
    assert server.imports == 0 and "Miso Soup" not in titles(server.db)


def test_two_files_with_one_name_are_refused(setup, tmp_path):
    server, sync, local = setup
    a = export(tmp_path, "x.json", "Miso Soup")
    b = tmp_path / "other" / "x.json"
    b.parent.mkdir()
    shutil.copy2(a, b)
    code, text = publish([a, b], server, sync)
    assert code == 1 and "same name" in text and server.imports == 0


def test_no_files_found(setup):
    server, sync, local = setup
    assert publish([], server, sync)[0] == 1


def test_server_import_keeps_the_last_backups_only(setup, tmp_path):
    server, sync, local = setup
    server.backups.mkdir()
    for n in range(KEEP_BACKUPS + 2):
        (server.backups / f"before-import-2026010{n}-000000.db").write_bytes(b"old")
    incoming = tmp_path / "incoming"
    incoming.mkdir()
    shutil.copy2(export(tmp_path, "new.json", "Miso Soup"), incoming / "new.json")
    server_run(server.db, incoming, server.backups)
    kept = sorted(p.name for p in server.backups.glob("before-import-*.db"))
    assert len(kept) == KEEP_BACKUPS and "before-import-20260100-000000.db" not in kept


def test_server_import_cleans_up_even_when_a_file_is_broken(tmp_path, monkeypatch, capsys):
    db = tmp_path / "reel-recipes.db"
    make_engine(db).dispose()
    monkeypatch.setattr("app.server_import.DB_PATH", db)
    incoming = tmp_path / "incoming"
    incoming.mkdir()
    (incoming / "broken.json").write_text("[{", encoding="utf-8")
    assert server_main([str(incoming)]) == 1
    assert "Nothing was imported" in capsys.readouterr().out
    assert not incoming.exists()
