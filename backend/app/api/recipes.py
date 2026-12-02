"""Browse recipes."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app import models
from app.api.deps import VISIBLE, get_session
from app.api.schemas import Page, RecipeSummary

router = APIRouter(prefix="/api/recipes", tags=["recipes"])


@router.get("", response_model=Page)
def list_recipes(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    session: Session = Depends(get_session),
) -> Page:
    """Imported and approved recipes, by title."""
    where = [VISIBLE]
    total = session.scalar(select(func.count()).select_from(models.Recipe).where(*where))
    recipes = session.scalars(
        select(models.Recipe)
        .where(*where)
        .options(selectinload(models.Recipe.reel), selectinload(models.Recipe.tags), selectinload(models.Recipe.ingredients))
        .order_by(models.Recipe.title_normalized, models.Recipe.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return Page(
        items=[RecipeSummary.of(r) for r in recipes],
        total=total, page=page, page_size=page_size, pages=(total + page_size - 1) // page_size,
    )
