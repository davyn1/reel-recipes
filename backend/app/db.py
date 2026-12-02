"""The SQLite database: one file, brought up to the latest migration whenever it is opened."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, event, inspect

from app.config import BACKEND_DIR

# The first migration: the tables as they were when databases were still made with create_all.
BASELINE_REVISION = "0001"


def alembic_config() -> Config:
    return Config(BACKEND_DIR / "alembic.ini")


def migrate(engine: Engine) -> None:
    """Upgrade the database to the latest migration, keeping its data.

    A database made before migrations existed has the baseline tables but no alembic_version;
    it is marked as being at the baseline, then upgraded like any other.
    """
    config = alembic_config()
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        tables = inspect(connection).get_table_names()
        if "recipes" in tables and "alembic_version" not in tables:
            command.stamp(config, BASELINE_REVISION)
        command.upgrade(config, "head")


def make_engine(path: str | Path) -> Engine:
    """An engine for the SQLite file at `path` (":memory:" for a throwaway one), migrated."""
    if str(path) == ":memory:":
        url = "sqlite://"
    else:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        url = f"sqlite:///{Path(path)}"
    # The API serves requests from a thread pool, so connections may move between threads.
    engine = create_engine(url, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _enforce_foreign_keys(dbapi_connection, _record):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    migrate(engine)
    return engine
