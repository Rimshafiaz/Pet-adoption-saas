"""use single display name per account

Revision ID: dc4a4cd9dfe8
Revises: b51d2e8a3b07
Create Date: 2026-12-02 03:37:16.700786

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "dc4a4cd9dfe8"
down_revision: str | Sequence[str] | None = "b51d2e8a3b07"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.alter_column("users", "full_name", new_column_name="display_name")
    op.drop_column("shelters", "name")


def downgrade() -> None:
    op.add_column("shelters", sa.Column("name", sa.String(length=120), nullable=True))
    op.execute(
        "UPDATE shelters SET name = users.display_name "
        "FROM users WHERE users.id = shelters.user_id"
    )
    op.alter_column("shelters", "name", nullable=False)
    op.alter_column("users", "display_name", new_column_name="full_name")
