"""remember when something was logged

Revision ID: c7d3e5a18f42
Revises: b41f7c2d90ae
Create Date: 2026-12-27
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c7d3e5a18f42"
down_revision: str | Sequence[str] | None = "b41f7c2d90ae"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# Both columns stay empty for existing rows, and the version before ignores them.
def upgrade() -> None:
    op.add_column(
        "quest_instances",
        sa.Column("logged_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "quest_instances",
        sa.Column("status_before_logging", sa.String(length=30), nullable=True),
    )
    op.create_check_constraint(
        op.f("ck_quest_instances_status_before_logging"),
        "quest_instances",
        "status_before_logging IN"
        " ('offered', 'accepted', 'done', 'expired', 'returned')",
    )
    op.create_check_constraint(
        op.f("ck_quest_instances_logged_columns"),
        "quest_instances",
        "status_before_logging IS NULL OR logged_at IS NOT NULL",
    )


def downgrade() -> None:
    op.drop_column("quest_instances", "status_before_logging")
    op.drop_column("quest_instances", "logged_at")
