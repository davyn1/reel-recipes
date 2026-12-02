from alembic import command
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
    # Databases made before migrations had the baseline tables (create_all at the time) and no
    # alembic_version: build exactly that.
    old = create_engine(f"sqlite:///{path}")
    config = alembic_config()
    with old.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, BASELINE_REVISION)
        connection.execute(text("drop table alembic_version"))
        connection.execute(text("insert into reels (id, url) values (1, 'https://www.instagram.com/reel/OLD/')"))
        connection.execute(text(
            "insert into recipes (id, reel_id, title, title_normalized, flags, review_status, raw_json,"
            " source_file, source_index, imported_at)"
            " values (1, 1, 'Old', 'old', '[]', 'approved', '{}', 'old.json', 0, '2026-01-01')"
        ))
        connection.execute(text("insert into ingredients (recipe_id, position, item) values (1, 0, 'Basil')"))
    old.dispose()

    engine = make_engine(path)
    assert current_revision(engine) == head_revision()
    with Session(engine) as session:
        assert session.scalar(select(models.Recipe.review_status)) == "approved"
        assert session.scalar(select(models.Ingredient.item_normalized)) == "basil"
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


def test_0002_fills_in_normalized_ingredient_names_for_existing_rows(tmp_path):
    """A database at 0001 with ingredients gets item_normalized filled in when upgraded."""
    path = tmp_path / "at_0001.db"
    engine = create_engine(f"sqlite:///{path}")
    config = alembic_config()
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "0001")
        connection.execute(text("insert into reels (id, url) values (1, 'u')"))
        connection.execute(text(
            "insert into recipes (id, reel_id, title_normalized, flags, raw_json, source_file, source_index, imported_at)"
            " values (1, 1, '', '[]', '{}', 'f', 0, '2026-01-01')"
        ))
        connection.execute(text(
            "insert into ingredients (recipe_id, position, item) values (1, 0, 'Cherry Tomatoes,'), (1, 1, NULL)"
        ))
    engine.dispose()

    engine = make_engine(path)
    with engine.connect() as connection:
        rows = connection.execute(text("select item, item_normalized from ingredients order by position")).all()
    engine.dispose()
    assert rows == [("Cherry Tomatoes,", "cherry tomatoes"), (None, None)]
