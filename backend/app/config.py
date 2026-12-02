import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = BACKEND_DIR.parent

# Real Muse exports (gitignored). Overridable so tests and CI never point at personal data.
DATA_DIR = Path(os.getenv("REEL_RECIPES_EXPORTS_DIR", PROJECT_DIR / "data"))
# Recipes checked by hand against their reels, for the accuracy check (gitignored with data/).
VERIFIED_DIR = Path(os.getenv("REEL_RECIPES_VERIFIED_DIR", PROJECT_DIR / "data" / "verified"))
# The SQLite database (gitignored, like everything in data/).
DB_PATH = Path(os.getenv("REEL_RECIPES_DB", PROJECT_DIR / "data" / "reel-recipes.db"))
