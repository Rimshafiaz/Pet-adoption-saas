"""add shelter contact and applicant contact

Revision ID: 5f2a9c41d7e3
Revises: ab21d901230c
Create Date: 2026-12-16 10:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "5f2a9c41d7e3"
down_revision: str | Sequence[str] | None = "ab21d901230c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "shelters", sa.Column("address", sa.String(length=200), nullable=True)
    )
    op.add_column(
        "shelters", sa.Column("contact_email", sa.String(length=254), nullable=True)
    )
    op.add_column(
        "adoption_applications", sa.Column("city", sa.String(length=80), nullable=True)
    )
    op.add_column(
        "adoption_applications",
        sa.Column("contact_phone", sa.String(length=30), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("adoption_applications", "contact_phone")
    op.drop_column("adoption_applications", "city")
    op.drop_column("shelters", "contact_email")
    op.drop_column("shelters", "address")
