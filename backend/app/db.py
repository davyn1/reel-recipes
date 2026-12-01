"""The SQLite database: one file, created with its tables on first use."""

from pathlib import Path

from sqlalchemy import Engine, create_engine, event

from app.models import Base


def make_engine(path: str | Path) -> Engine:
    """An engine for the SQLite file at `path` (":memory:" for a throwaway one), tables created."""
    if str(path) == ":memory:":
        url = "sqlite://"
    else:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        url = f"sqlite:///{Path(path)}"
    engine = create_engine(url)

    @event.listens_for(engine, "connect")
    def _enforce_foreign_keys(dbapi_connection, _record):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    return engine
