"""ingredient item_normalized, for case-insensitive search

Adds ingredients.item_normalized and fills it in for ingredients already stored.

Revision ID: 0002
Revises: 0001
"""
import re
import unicodedata
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _normalize(text: str | None) -> str | None:
    # A copy of app.importer.schema.normalize_text as it is today, so this migration keeps
    # doing the same thing if that function changes later.
    folded = unicodedata.normalize("NFKC", text or "").casefold()
    return " ".join(re.sub(r"[^\w]+", " ", folded).split()) or None


def upgrade() -> None:
    with op.batch_alter_table("ingredients", schema=None) as batch_op:
        batch_op.add_column(sa.Column("item_normalized", sa.String(), nullable=True))
        batch_op.create_index(batch_op.f("ix_ingredients_item_normalized"), ["item_normalized"], unique=False)

    ingredients = sa.table("ingredients", sa.column("id", sa.Integer), sa.column("item", sa.String),
                           sa.column("item_normalized", sa.String))
    connection = op.get_bind()
    for row in connection.execute(sa.select(ingredients.c.id, ingredients.c.item)).all():
        connection.execute(
            ingredients.update().where(ingredients.c.id == row.id).values(item_normalized=_normalize(row.item))
        )


def downgrade() -> None:
    with op.batch_alter_table("ingredients", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_ingredients_item_normalized"))
        batch_op.drop_column("item_normalized")
