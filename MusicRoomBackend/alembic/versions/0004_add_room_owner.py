"""add an owner to rooms

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-08 00:00:00+00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Nullable: rooms that already exist have no owner to give them.
    op.add_column("rooms", sa.Column("owner_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "fk_rooms_owner_id", "rooms", "users", ["owner_id"], ["id"], ondelete="CASCADE"
    )
    op.create_index("ix_rooms_owner_id", "rooms", ["owner_id"])


def downgrade() -> None:
    op.drop_index("ix_rooms_owner_id", table_name="rooms")
    op.drop_constraint("fk_rooms_owner_id", "rooms", type_="foreignkey")
    op.drop_column("rooms", "owner_id")
