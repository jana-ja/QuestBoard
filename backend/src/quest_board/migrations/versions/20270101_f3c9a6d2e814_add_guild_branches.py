"""add guild branches

Revision ID: f3c9a6d2e814
Revises: d5b8e31f7a06
Create Date: 2027-01-01
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f3c9a6d2e814"
down_revision: str | Sequence[str] | None = "d5b8e31f7a06"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Written out: a migration must not change when the code does.
KNOWN = (
    "ARRAY['cleaning', 'house_and_yard', 'paperwork', 'decluttering', 'sport',"
    " 'health', 'self_care', 'craft', 'art', 'psyche', 'self_expression', 'leisure',"
    " 'friends', 'family']::text[]"
)


# The version before does not know these columns. It saves quests without branches (the
# default) and completes them without branches in the snapshot (NULL).
def upgrade() -> None:
    op.add_column(
        "quests",
        sa.Column("branches", sa.ARRAY(sa.Text()), server_default="{}", nullable=False),
    )
    op.add_column(
        "quest_instances",
        sa.Column("snapshot_branches", sa.ARRAY(sa.Text()), nullable=True),
    )
    op.create_check_constraint(
        op.f("ck_quests_branches"), "quests", f"branches <@ {KNOWN}"
    )
    op.create_check_constraint(
        op.f("ck_quest_instances_snapshot_branches"),
        "quest_instances",
        f"snapshot_branches <@ {KNOWN}",
    )


def downgrade() -> None:
    op.drop_column("quest_instances", "snapshot_branches")
    op.drop_column("quests", "branches")
