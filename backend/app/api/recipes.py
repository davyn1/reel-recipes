"""Browse, search and view recipes."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import exists, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app import models
from app.api.deps import VISIBLE, get_session
from app.api.schemas import Page, RecipeDetail, RecipeSummary
from app.importer.schema import normalize_text
from app.search import search_forms

router = APIRouter(prefix="/api/recipes", tags=["recipes"])


def _contains(column, needle: str):
    """Substring match. Normalized text holds only letters, digits, "_" and spaces, so "_" is the
    only LIKE wildcard left to escape ("!" is never in it, which makes it a safe escape)."""
    return column.like(f"%{needle.replace('_', '!_')}%", escape="!")


def matches(q: str):
    """Title or any ingredient name contains the query, compared in normalized form, so
    "Tomato", "tomato" and "TOMATO!" all find "Cherry tomatoes", and in any of its singular or
    plural forms (app/search.py), so "tomatoes" finds "Tomato paste" too."""
    needles = search_forms(normalize_text(q))
    in_ingredients = exists().where(
        models.Ingredient.recipe_id == models.Recipe.id,
        or_(*(_contains(models.Ingredient.item_normalized, n) for n in needles)),
    )
    return or_(*(_contains(models.Recipe.title_normalized, n) for n in needles), in_ingredients)


@router.get("", response_model=Page)
def list_recipes(
    q: str | None = Query(None, max_length=200, description="search titles and ingredient names"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    session: Session = Depends(get_session),
) -> Page:
    """Imported and approved recipes, by title; with `q`, only those whose title or an
    ingredient matches. A query with no letters or digits is ignored."""
    where = [VISIBLE]
    if q and normalize_text(q):
        where.append(matches(q))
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


@router.get("/{recipe_id}", response_model=RecipeDetail)
def get_recipe(recipe_id: int, session: Session = Depends(get_session)) -> RecipeDetail:
    """One recipe in full. Pending and rejected recipes are 404 here; see the review queue."""
    recipe = session.scalar(select(models.Recipe).where(models.Recipe.id == recipe_id, VISIBLE))
    if recipe is None:
        raise HTTPException(status_code=404, detail=f"no recipe {recipe_id}")
    return RecipeDetail.of(recipe)
