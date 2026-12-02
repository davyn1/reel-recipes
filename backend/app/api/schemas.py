"""API response shapes. Every normalized value is sent next to the original it came from."""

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
