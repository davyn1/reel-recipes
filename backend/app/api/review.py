"""The review queue: recipes the importer flagged, with their reasons, and the decision on each."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_session
from app import models
from app.api.schemas import RecipeDetail, ReviewDecision, ReviewQueue
from app.review import flagged_recipes, set_review_status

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


@router.post("/{recipe_id}", response_model=RecipeDetail)
def decide(recipe_id: int, decision: ReviewDecision, session: Session = Depends(get_session)) -> RecipeDetail:
    """Approve or reject a flagged recipe (or put it back as pending). An approved recipe shows up
    in browse and search; a rejected one stays out but is kept. The decision survives reimports."""
    recipe = session.get(models.Recipe, recipe_id)
    if recipe is None:
        raise HTTPException(status_code=404, detail=f"no recipe {recipe_id}")
    if recipe.review_status is None:
        raise HTTPException(status_code=409, detail=f"recipe {recipe_id} wasn't flagged, so it has nothing to review")
    set_review_status(session, [recipe_id], decision.status)
    session.commit()
    return RecipeDetail.of(recipe)
