"""Shared API dependencies: a database session per request."""

from collections.abc import Iterator
from functools import cache

from sqlalchemy import Engine, or_
from sqlalchemy.orm import Session

from app import models
from app.config import DB_PATH
from app.db import make_engine


@cache
def get_engine() -> Engine:
    """Opened (and migrated) on first use, not at import, so tests never touch the real database."""
    return make_engine(DB_PATH)


def get_session() -> Iterator[Session]:
    with Session(get_engine()) as session:
        yield session


# What browse, search and the recipe view show: recipes that never needed review, and approved
# ones. Pending and rejected recipes appear only in the review queue.
VISIBLE = or_(models.Recipe.review_status.is_(None), models.Recipe.review_status == "approved")
