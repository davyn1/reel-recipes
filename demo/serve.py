"""Run the API on made-up recipes, for demos and screenshots (never your real data).

    backend/.venv/Scripts/python demo/serve.py      # API on port 8000, as the frontend expects

Each start rebuilds demo/demo.db (gitignored) from demo/demo_export.json, then makes the review
queue show every tab: one held-back recipe approved, one rejected, the rest waiting.
"""

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB = HERE / "demo.db"
os.environ["REEL_RECIPES_DB"] = str(DB)  # before the app reads its config
sys.path.insert(0, str(HERE.parent / "backend"))

import uvicorn  # noqa: E402
from sqlalchemy import select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app import models  # noqa: E402
from app.db import make_engine  # noqa: E402
from app.importer.run import import_files  # noqa: E402
from app.review import set_review_status  # noqa: E402

DECISIONS = {"Crispy Chickpea Wraps": "approved", "Pink Smoothie": "rejected"}


def build() -> None:
    DB.unlink(missing_ok=True)
    engine = make_engine(DB)
    with Session(engine) as session, session.begin():
        import_files(session, [HERE / "demo_export.json"])
        for title, status in DECISIONS.items():
            recipe_id = session.scalar(select(models.Recipe.id).where(models.Recipe.title == title))
            set_review_status(session, [recipe_id], status)
    engine.dispose()


if __name__ == "__main__":
    build()
    uvicorn.run("app.main:app", port=8000)
