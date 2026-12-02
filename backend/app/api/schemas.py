"""API response shapes. Every normalized value is sent next to the original it came from."""

from typing import Literal

from pydantic import BaseModel

from app import models


class AmountOut(BaseModel):
    text: str | None  # as Muse gave it
    min: float | None
    max: float | None


class TagOut(BaseModel):
    tag: str  # as written, for display
    normalized: str


class RecipeSummary(BaseModel):
    id: int
    title: str | None
    creator: str | None
    reel_url: str
    tags: list[TagOut]
    ingredient_count: int
    review_status: str | None  # None, or "approved" once reviewed

    @classmethod
    def of(cls, r: models.Recipe) -> "RecipeSummary":
        return cls(
            id=r.id, title=r.title, creator=r.creator, reel_url=r.reel.url,
            tags=[TagOut(tag=t.tag, normalized=t.tag_normalized) for t in r.tags],
            ingredient_count=len(r.ingredients), review_status=r.review_status,
        )


class Page(BaseModel):
    items: list[RecipeSummary]
    total: int
    page: int
    page_size: int
    pages: int


class IngredientOut(BaseModel):
    position: int
    item: str | None  # as Muse wrote it
    item_normalized: str | None
    quantity: AmountOut  # text as given, min/max when it could be read
    unit: str | None  # as Muse wrote it
    unit_normalized: str | None
    notes: str | None


class RecipeDetail(BaseModel):
    id: int
    title: str | None
    creator: str | None
    reel_url: str  # the original reel
    source: str | None  # what Muse read: "caption" or "mixed"
    servings: AmountOut
    prep_minutes: AmountOut
    cook_minutes: AmountOut
    ingredients: list[IngredientOut]
    steps: list[str]
    tags: list[TagOut]
    flags: list[str]
    review_status: str | None
    review_reason: str | None

    @classmethod
    def of(cls, r: models.Recipe) -> "RecipeDetail":
        amount = lambda name: AmountOut(  # noqa: E731
            text=getattr(r, f"{name}_text"), min=getattr(r, f"{name}_min"), max=getattr(r, f"{name}_max")
        )
        return cls(
            id=r.id, title=r.title, creator=r.creator, reel_url=r.reel.url, source=r.source,
            servings=amount("servings"), prep_minutes=amount("prep_minutes"), cook_minutes=amount("cook_minutes"),
            ingredients=[
                IngredientOut(
                    position=i.position, item=i.item, item_normalized=i.item_normalized,
                    quantity=AmountOut(text=i.quantity_text, min=i.quantity_min, max=i.quantity_max),
                    unit=i.unit, unit_normalized=i.unit_normalized, notes=i.notes,
                )
                for i in r.ingredients
            ],
            steps=[s.text for s in r.steps],
            tags=[TagOut(tag=t.tag, normalized=t.tag_normalized) for t in r.tags],
            flags=r.flags, review_status=r.review_status, review_reason=r.review_reason,
        )


class ReviewQueue(BaseModel):
    items: list[RecipeDetail]  # in full, so each can be checked against its reel before deciding
    total: int


class ReviewDecision(BaseModel):
    status: Literal["approved", "rejected", "pending"]  # "pending" puts it back in the queue
