"""limit from and due date to one time quests

Revision ID: b41f7c2d90ae
Revises: 6ef71d39c942
Create Date: 2026-12-24
"""

from collections.abc import Sequence

from alembic import op

revision: str = "b41f7c2d90ae"
down_revision: str | Sequence[str] | None = "6ef71d39c942"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# Written by hand: Alembic does not notice changed CHECK constraints.
def upgrade() -> None:
    op.create_check_constraint(
        op.f("ck_quests_from_requires_once"),
        "quests",
        "binding_type <> 'from' OR recurrence_type = 'once'",
    )
    op.create_check_constraint(
        op.f("ck_quests_due_date_requires_once"),
        "quests",
        "due_date IS NULL OR recurrence_type = 'once'",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_quests_due_date_requires_once"), "quests")
    op.drop_constraint(op.f("ck_quests_from_requires_once"), "quests")
