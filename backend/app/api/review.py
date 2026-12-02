"""The review queue: recipes the importer flagged, with their reasons, and the decision on each."""

from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_session
from app.api.schemas import RecipeDetail, ReviewQueue
from app.review import flagged_recipes

router = APIRouter(prefix="/api/review", tags=["review"])


@router.get("", response_model=ReviewQueue)
def review_queue(
    status: Literal["pending", "approved", "rejected", "all"] = Query("pending"),
    session: Session = Depends(get_session),
) -> ReviewQueue:
    """Flagged recipes waiting for a decision (or, with `status`, the decided ones), oldest first."""
    recipes = flagged_recipes(session, include_decided=status != "pending")
    if status not in ("pending", "all"):
        recipes = [r for r in recipes if r.review_status == status]
    return ReviewQueue(items=[RecipeDetail.of(r) for r in recipes], total=len(recipes))
