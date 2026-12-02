"""The recipe schema: what one record in a Muse export becomes.

Only two things make a record invalid (rejected): it isn't an object, or it has no reel_url.
Everything else is accepted as far as it can be read, and what's missing or unreadable is
left empty, never filled in. flags.py then decides whether the recipe needs review.

Cleaning rules (from reel-map): null and "" both mean unknown; strings are stripped.
Original text is kept next to anything normalized (units, tags, quantities, times).
The record exactly as Muse sent it is kept separately by the loader.
"""

import json
import math
import re
import unicodedata
from collections.abc import Callable
from typing import Any

from pydantic import BaseModel, ConfigDict, computed_field, field_validator, model_validator

from app.importer.amounts import minutes_range, number_range, servings_range
from app.importer.units import normalize_unit
from app.importer.urls import normalize_reel_url


class Amount(BaseModel):
    """A value Muse gave as a number or text: the text as given, and min/max when it could be read."""

    model_config = ConfigDict(frozen=True)

    text: str | None = None
    min: float | None = None
    max: float | None = None

    @property
    def unparsed(self) -> bool:
        """Muse gave something, but it isn't a number or range we can read."""
        return self.text is not None and self.min is None


def clean_text(value: Any) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        value = str(value)
    return value.strip() or None


def to_amount(value: Any, parse: Callable[[str], tuple[float, float] | None]) -> Amount:
    if isinstance(value, Amount):
        return value
    if value is None or (isinstance(value, str) and not value.strip()):
        return Amount()
    if isinstance(value, bool):  # JSON true/false is not a number
        return Amount(text=json.dumps(value))
    if isinstance(value, (int, float)):
        if math.isfinite(value) and value >= 0:
            return Amount(text=str(value), min=float(value), max=float(value))
        return Amount(text=str(value))
    if isinstance(value, str):
        text = value.strip()
        parsed = parse(text)
        return Amount(text=text, min=parsed[0], max=parsed[1]) if parsed else Amount(text=text)
    return Amount(text=json.dumps(value, ensure_ascii=False))  # a list or object: kept, never read


def normalize_text(text: str | None) -> str:
    """For matching: case, Unicode forms, punctuation and spacing are ignored ("Grandma’s  Noodles!"
    and "grandma s noodles" match). Used for recipe titles and ingredient names."""
    folded = unicodedata.normalize("NFKC", text or "").casefold()
    return " ".join(re.sub(r"[^\w]+", " ", folded).split())


normalize_title = normalize_text  # dedup and search on titles


class Ingredient(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")

    item: str | None = None
    quantity: Amount = Amount()
    unit: str | None = None  # as Muse wrote it
    notes: str | None = None

    @computed_field
    @property
    def unit_normalized(self) -> str | None:
        """"tbsp" for tbs/tbsp/tablespoons, "lb" for lb/lbs/pound, …; None if the unit isn't known."""
        return normalize_unit(self.unit)

    @computed_field
    @property
    def item_normalized(self) -> str | None:
        """For search: "Cherry Tomatoes," -> "cherry tomatoes"; None without an item."""
        return normalize_text(self.item) or None

    @field_validator("item", "unit", "notes", mode="before")
    @classmethod
    def _text(cls, value: Any) -> str | None:
        return clean_text(value)

    @field_validator("quantity", mode="before")
    @classmethod
    def _quantity(cls, value: Any) -> Amount:
        return to_amount(value, number_range)




class Recipe(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")

    reel_url: str
    title: str | None = None
    creator: str | None = None
    ingredients: list[Ingredient] = []
    steps: list[str] = []
    servings: Amount = Amount()
    prep_minutes: Amount = Amount()
    cook_minutes: Amount = Amount()
    tags: list[str] = []
    # Where Muse says it read the recipe from: "caption", or "mixed" (caption plus the video).
    # Not in the requested format, but Muse sends it, and the accuracy check can compare by it.
    source: str | None = None
    # Fields Muse sent in a shape that can't be read ("ingredients", "steps", "tags"). The parts
    # that can't be read are left out here; the original record still has them.
    unreadable: list[str] = []

    @model_validator(mode="before")
    @classmethod
    def _sort_out_shapes(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            raise ValueError(f"record is a {type(data).__name__}, not an object")
        data = dict(data)
        data.setdefault("reel_url", None)  # so a missing key gets the same clear reason as null
        unreadable = []

        ingredients = data.get("ingredients")
        if ingredients is None:
            data["ingredients"] = []
        elif isinstance(ingredients, list):
            data["ingredients"] = [i for i in ingredients if isinstance(i, dict)]
            if len(data["ingredients"]) != len(ingredients):
                unreadable.append("ingredients")
        else:
            data["ingredients"] = []
            unreadable.append("ingredients")

        for key in ("steps", "tags"):
            value = data.get(key)
            if value is None:
                data[key] = []
            elif isinstance(value, list):
                texts = [v for v in value if isinstance(v, str)]
                if len(texts) != len(value):
                    unreadable.append(key)
                data[key] = [t.strip() for t in texts if t.strip()]
            else:
                data[key] = []
                unreadable.append(key)

        data["unreadable"] = unreadable
        return data

    @field_validator("reel_url", mode="before")
    @classmethod
    def _reel_url(cls, value: Any) -> str:
        if value is None or (isinstance(value, str) and not value.strip()):
            raise ValueError("no reel_url")
        if not isinstance(value, str):
            raise ValueError(f"reel_url is a {type(value).__name__}, not text")
        return normalize_reel_url(value)

    @field_validator("title", "creator", "source", mode="before")
    @classmethod
    def _text(cls, value: Any) -> str | None:
        return clean_text(value)

    @computed_field
    @property
    def tags_normalized(self) -> list[str]:
        """For search: lowercase, without repeats, in Muse's order. `tags` keeps them as written, for display."""
        return list(dict.fromkeys(t.casefold() for t in self.tags))

    @field_validator("servings", mode="before")
    @classmethod
    def _servings(cls, value: Any) -> Amount:
        return to_amount(value, servings_range)

    @field_validator("prep_minutes", "cook_minutes", mode="before")
    @classmethod
    def _minutes(cls, value: Any) -> Amount:
        return to_amount(value, minutes_range)

    @property
    def dedupe_key(self) -> tuple[str, str]:
        """One reel can hold several recipes, so a recipe is the reel plus its title."""
        return self.reel_url, normalize_title(self.title)
