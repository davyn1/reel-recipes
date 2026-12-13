"""Demo mode: the public, try-it-yourself copy of the app (REEL_RECIPES_DEMO=true).

Runs as its own server with its own throwaway database, never the real one. On start, and again
every RESET_HOURS, the database is emptied and refilled with made-up recipes by made-up creators
(demo/demo_export.json, in Muse's export format, imported by the normal importer). A few held-back
recipes get decisions so every review tab has something to show. Visitors can approve and reject
freely; the next reset puts everything back.
"""

import os
import threading
from pathlib import Path

from sqlalchemy import Engine, delete, select
from sqlalchemy.orm import Session

from app import models
from app.config import PROJECT_DIR
from app.importer.run import import_files
from app.review import set_review_status

DEMO = os.getenv("REEL_RECIPES_DEMO", "").lower() in ("1", "true", "yes")
RESET_HOURS = 24
SAMPLE = Path(os.getenv("REEL_RECIPES_DEMO_EXPORT", PROJECT_DIR / "demo" / "demo_export.json"))
DECISIONS = {"Crispy Chickpea Wraps": "approved", "Pink Smoothie": "rejected"}

_reset_lock = threading.Lock()


def reset(engine: Engine, sample: Path = SAMPLE) -> None:
    """Empty every table and fill them with the sample, in one transaction: a request arriving
    meanwhile sees the old data or the new, never half of each."""
    with _reset_lock, Session(engine) as session, session.begin():
        for table in reversed(models.Base.metadata.sorted_tables):
            session.execute(delete(table))
        import_files(session, [sample])
        session.flush()
        for title, status in DECISIONS.items():
            recipe_id = session.scalar(select(models.Recipe.id).where(models.Recipe.title == title))
            if recipe_id is not None:
                set_review_status(session, [recipe_id], status)


def reset_periodically(engine: Engine, hours: float = RESET_HOURS) -> None:
    """Reset every `hours` in a background thread (the machine also resets on every start)."""

    def loop() -> None:
        while True:
            threading.Event().wait(hours * 3600)
            reset(engine)

    threading.Thread(target=loop, name="demo-reset", daemon=True).start()
