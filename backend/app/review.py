"""The review queue: recipes the importer flagged, and your decision on each.

    python -m app.review [list] [--all] [--db PATH]    recipes waiting for review (--all: decided ones too)
    python -m app.review approve ID [ID ...]             approve them
    python -m app.review reject ID [ID ...]              reject them
    python -m app.review pending ID [ID ...]             put them back in the queue

Only recipes that needed review have a review status. A decision is kept when the same
export is imported again.
"""

import argparse
import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.config import DB_PATH
from app.db import make_engine


class ReviewError(Exception):
    pass


def flagged_recipes(session: Session, include_decided: bool = False) -> list[models.Recipe]:
    statuses = models.REVIEW_STATUSES if include_decided else ("pending",)
    query = select(models.Recipe).where(models.Recipe.review_status.in_(statuses)).order_by(models.Recipe.id)
    return list(session.scalars(query))


def set_review_status(session: Session, recipe_ids: list[int], status: str) -> list[models.Recipe]:
    """Set every recipe's status, or none of them if any id is wrong."""
    if status not in models.REVIEW_STATUSES:
        raise ReviewError(f"unknown review status {status!r}")
    recipes = []
    for recipe_id in recipe_ids:
        recipe = session.get(models.Recipe, recipe_id)
        if recipe is None:
            raise ReviewError(f"no recipe {recipe_id}")
        if recipe.review_status is None:
            raise ReviewError(f"recipe {recipe_id} ({recipe.title}) wasn't flagged, so it has nothing to review")
        recipes.append(recipe)
    for recipe in recipes:
        recipe.review_status = status
        recipe.reviewed_at = None if status == "pending" else models.utcnow()
    return recipes


def _describe(recipe: models.Recipe) -> str:
    return (
        f"  {recipe.id:>4}  [{recipe.review_status}]  {recipe.title or '(no title)'}\n"
        f"        {recipe.review_reason}\n"
        f"        {recipe.reel.url}  ({recipe.source_file}#{recipe.source_index})"
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", nargs="?", default="list", choices=("list", "approve", "reject", "pending"))
    parser.add_argument("ids", nargs="*", type=int, help="recipe ids (for approve, reject, pending)")
    parser.add_argument("--all", action="store_true", help="list decided recipes too")
    parser.add_argument("--db", default=DB_PATH, help=f"SQLite file (default: {DB_PATH})")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    engine = make_engine(args.db)
    try:
        if args.action == "list":
            with Session(engine) as session:
                recipes = flagged_recipes(session, include_decided=args.all)
                if not recipes:
                    print("Nothing to review." if not args.all else "No flagged recipes.")
                for recipe in recipes:
                    print(_describe(recipe))
            return 0
        if not args.ids:
            parser.error(f"{args.action} needs at least one recipe id")
        status = {"approve": "approved", "reject": "rejected", "pending": "pending"}[args.action]
        try:
            with Session(engine) as session, session.begin():
                for recipe in set_review_status(session, args.ids, status):
                    print(f"  {recipe.id:>4}  {recipe.title or '(no title)'}: {status}")
        except ReviewError as e:
            print(f"Nothing changed: {e}")
            return 1
        return 0
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
