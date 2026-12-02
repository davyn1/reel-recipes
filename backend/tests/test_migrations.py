from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.orm import Session

from app import models
from app.db import BASELINE_REVISION, alembic_config, make_engine


def current_revision(engine):
    with engine.connect() as connection:
        return MigrationContext.configure(connection).get_current_revision()


def head_revision():
    return ScriptDirectory.from_config(alembic_config()).get_current_head()


def test_a_new_database_is_migrated_to_head(tmp_path):
    engine = make_engine(tmp_path / "new.db")
    assert current_revision(engine) == head_revision()
    engine.dispose()


def test_migrations_match_the_models(tmp_path):
    """If this fails, app/models.py changed without a migration: run alembic revision --autogenerate."""
    engine = make_engine(tmp_path / "new.db")
    with engine.connect() as connection:
        diff = compare_metadata(MigrationContext.configure(connection), models.Base.metadata)
    engine.dispose()
    assert diff == []


def test_a_database_from_before_migrations_is_adopted_with_its_data(tmp_path):
    path = tmp_path / "old.db"
    old = create_engine(f"sqlite:///{path}")
    models.Base.metadata.create_all(old)  # how databases were made before migrations
    with Session(old) as session, session.begin():
        reel = models.Reel(url="https://www.instagram.com/reel/OLD/")
        session.add(models.Recipe(
            reel=reel, title="Old", title_normalized="old", flags=[], review_status="approved",
            raw_json="{}", source_file="old.json", source_index=0,
        ))
    old.dispose()

    engine = make_engine(path)
    assert current_revision(engine) == head_revision()
    with Session(engine) as session:
        assert session.scalar(select(models.Recipe.review_status)) == "approved"
    engine.dispose()


def test_opening_twice_is_harmless(tmp_path):
    make_engine(tmp_path / "db.db").dispose()
    engine = make_engine(tmp_path / "db.db")
    with engine.connect() as connection:
        assert connection.execute(text("select count(*) from alembic_version")).scalar() == 1
    engine.dispose()


def test_baseline_is_the_first_revision():
    script = ScriptDirectory.from_config(alembic_config())
    assert script.get_revision(BASELINE_REVISION).down_revision is None


def test_in_memory_databases_are_migrated_too():
    engine = make_engine(":memory:")
    assert "recipes" in inspect(engine).get_table_names()
    engine.dispose()
