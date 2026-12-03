"""The API's database engine: opened and migrated once, however many first requests arrive at once."""

from concurrent.futures import ThreadPoolExecutor

from sqlalchemy import inspect

from app.api import deps


def test_simultaneous_first_requests_share_one_migrated_engine(tmp_path, monkeypatch):
    monkeypatch.setattr(deps, "DB_PATH", tmp_path / "fresh.db")
    monkeypatch.setattr(deps, "_engine", None)
    with ThreadPoolExecutor(8) as pool:
        engines = list(pool.map(lambda _: deps.get_engine(), range(8)))  # crashed before the lock
    assert len({id(e) for e in engines}) == 1
    assert "recipes" in inspect(engines[0]).get_table_names()
    engines[0].dispose()
