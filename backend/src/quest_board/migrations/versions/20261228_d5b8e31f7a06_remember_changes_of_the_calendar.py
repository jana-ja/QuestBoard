"""remember changes of the calendar

Revision ID: d5b8e31f7a06
Revises: a4c81f0e5b27
Create Date: 2026-12-28
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d5b8e31f7a06"
down_revision: str | Sequence[str] | None = "a4c81f0e5b27"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# Both columns stay empty for existing rows, and the version before ignores them.
def upgrade() -> None:
    op.add_column("users", sa.Column("anchor_day", sa.Date(), nullable=True))
    op.add_column(
        "users", sa.Column("anchor_start", sa.DateTime(timezone=True), nullable=True)
    )
    op.create_check_constraint(
        op.f("ck_users_anchor_columns"),
        "users",
        "(anchor_day IS NULL) = (anchor_start IS NULL)",
    )


def downgrade() -> None:
    op.drop_column("users", "anchor_start")
    op.drop_column("users", "anchor_day")
