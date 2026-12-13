"""Run the API on made-up recipes, for demos and screenshots (never your real data).

    backend/.venv/Scripts/python demo/serve.py      # API on port 8000, as the frontend expects

Each start resets demo/demo.db (gitignored) to demo/demo_export.json, the same way the public
demo does (backend/app/demo.py): one held-back recipe approved, one rejected, the rest waiting.
"""

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB = HERE / "demo.db"
os.environ["REEL_RECIPES_DB"] = str(DB)  # before the app reads its config
sys.path.insert(0, str(HERE.parent / "backend"))

import uvicorn  # noqa: E402

from app.db import make_engine  # noqa: E402
from app.demo import reset  # noqa: E402


def build() -> None:
    engine = make_engine(DB)
    reset(engine, HERE / "demo_export.json")
    engine.dispose()


if __name__ == "__main__":
    build()
    uvicorn.run("app.main:app", port=8000)
