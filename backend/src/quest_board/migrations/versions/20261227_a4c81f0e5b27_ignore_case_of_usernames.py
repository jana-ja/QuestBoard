"""ignore the case of usernames

Revision ID: a4c81f0e5b27
Revises: e2a94c7b6d13
Create Date: 2026-12-27
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a4c81f0e5b27"
down_revision: str | Sequence[str] | None = "e2a94c7b6d13"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# Stricter than the constraint it replaces. Fails if two names differ only in their
# case: then somebody has to rename one of them first.
def upgrade() -> None:
    op.create_index(
        "uq_users_username_lower", "users", [sa.text("lower(username)")], unique=True
    )
    op.drop_constraint(op.f("uq_users_username"), "users", type_="unique")


def downgrade() -> None:
    op.create_unique_constraint(op.f("uq_users_username"), "users", ["username"])
    op.drop_index("uq_users_username_lower", table_name="users")
