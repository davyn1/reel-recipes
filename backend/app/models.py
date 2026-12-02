"""Database tables.

Every normalized value is stored next to the original it came from: quantity text with its
parsed min/max, the unit as written with its normalized form, tags as written with their
lowercase form. Each recipe also keeps the record exactly as Muse sent it (raw_json), with the
file and position it came from, so any recipe can be traced back for the accuracy check.

A reel holds one or more recipes; a recipe is unique by its reel plus its normalized title.
"""

from datetime import datetime, timezone

from sqlalchemy import JSON, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

# A recipe that needed review starts as "pending"; approving or rejecting it is the owner's call.
# Recipes that didn't need review have no review status.
REVIEW_STATUSES = ("pending", "approved", "rejected")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Reel(Base):
    __tablename__ = "reels"

    id: Mapped[int] = mapped_column(primary_key=True)
    url: Mapped[str] = mapped_column(unique=True)  # normalized: https://www.instagram.com/reel/<id>/

    recipes: Mapped[list["Recipe"]] = relationship(back_populates="reel")


class Recipe(Base):
    __tablename__ = "recipes"
    __table_args__ = (UniqueConstraint("reel_id", "title_normalized"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    reel_id: Mapped[int] = mapped_column(ForeignKey("reels.id"))
    title: Mapped[str | None]
    title_normalized: Mapped[str]  # for dedup; "" when there is no title
    creator: Mapped[str | None]
    source: Mapped[str | None]  # what Muse says it read: "caption" or "mixed"

    servings_text: Mapped[str | None]
    servings_min: Mapped[float | None]
    servings_max: Mapped[float | None]
    prep_minutes_text: Mapped[str | None]
    prep_minutes_min: Mapped[float | None]
    prep_minutes_max: Mapped[float | None]
    cook_minutes_text: Mapped[str | None]
    cook_minutes_min: Mapped[float | None]
    cook_minutes_max: Mapped[float | None]

    flags: Mapped[list[str]] = mapped_column(JSON, default=list)  # every flag, review and info
    review_status: Mapped[str | None]  # None, or one of REVIEW_STATUSES
    review_reason: Mapped[str | None]  # why it needed review
    reviewed_at: Mapped[datetime | None]

    raw_json: Mapped[str] = mapped_column(Text)  # the record as Muse sent it
    source_file: Mapped[str]
    source_index: Mapped[int]  # position in that file
    imported_at: Mapped[datetime] = mapped_column(default=utcnow)

    reel: Mapped[Reel] = relationship(back_populates="recipes")
    ingredients: Mapped[list["Ingredient"]] = relationship(
        back_populates="recipe", order_by="Ingredient.position", cascade="all, delete-orphan"
    )
    steps: Mapped[list["Step"]] = relationship(order_by="Step.position", cascade="all, delete-orphan")
    tags: Mapped[list["Tag"]] = relationship(order_by="Tag.position", cascade="all, delete-orphan")


class Ingredient(Base):
    """In Muse's order, never merged: the same item can appear twice for different uses."""

    __tablename__ = "ingredients"

    id: Mapped[int] = mapped_column(primary_key=True)
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.id"), index=True)
    position: Mapped[int]
    item: Mapped[str | None]  # as Muse wrote it
    item_normalized: Mapped[str | None] = mapped_column(index=True)  # for search: lowercase, no punctuation
    quantity_text: Mapped[str | None]  # as Muse gave it: "1 1/2", "6-7", "a pinch"
    quantity_min: Mapped[float | None]
    quantity_max: Mapped[float | None]
    unit: Mapped[str | None]  # as Muse wrote it
    unit_normalized: Mapped[str | None]
    notes: Mapped[str | None]

    recipe: Mapped[Recipe] = relationship(back_populates="ingredients")


class Step(Base):
    __tablename__ = "steps"

    id: Mapped[int] = mapped_column(primary_key=True)
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.id"), index=True)
    position: Mapped[int]
    text: Mapped[str]


class Tag(Base):
    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(primary_key=True)
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.id"), index=True)
    position: Mapped[int]
    tag: Mapped[str]  # as written, for display
    tag_normalized: Mapped[str] = mapped_column(index=True)  # lowercase, for search


class RejectedRecord(Base):
    """A record that couldn't be imported (not an object, or no reel_url), kept as sent.
    Stored once per distinct record, so importing the same file again adds nothing."""

    __tablename__ = "rejected_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    reason: Mapped[str]
    raw_json: Mapped[str] = mapped_column(Text)
    raw_sha256: Mapped[str] = mapped_column(unique=True)
    source_file: Mapped[str]
    source_index: Mapped[int]
    imported_at: Mapped[datetime] = mapped_column(default=utcnow)
