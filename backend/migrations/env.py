"""Alembic environment. Uses the connection the app hands over (app.db.migrate), or opens
the database at app.config.DB_PATH when run from the alembic command line."""

from alembic import context
from sqlalchemy import create_engine

from app.config import DB_PATH
from app.models import Base

config = context.config
target_metadata = Base.metadata


def run(connection) -> None:
    # SQLite can't alter most columns in place; batch mode rebuilds the table instead.
    context.configure(connection=connection, target_metadata=target_metadata, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


connection = config.attributes.get("connection")
if connection is not None:
    run(connection)
else:
    engine = create_engine(f"sqlite:///{DB_PATH}")
    with engine.begin() as conn:
        run(conn)
    engine.dispose()
