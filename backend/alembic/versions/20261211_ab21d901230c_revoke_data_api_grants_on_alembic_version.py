"""revoke data api grants on alembic version

Revision ID: ab21d901230c
Revises: dc4a4cd9dfe8
Create Date: 2026-12-11 19:29:55.678365

"""

from collections.abc import Sequence

from alembic import op

revision: str = "ab21d901230c"
down_revision: str | Sequence[str] | None = "dc4a4cd9dfe8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLE = "public.alembic_version"
DATA_API_ROLES = ("anon", "authenticated")


def _for_existing_roles(statement: str) -> str:
    roles = ", ".join(f"'{role}'" for role in DATA_API_ROLES)
    return f"""
    DO $$
    DECLARE role_name text;
    BEGIN
        FOR role_name IN SELECT rolname FROM pg_roles WHERE rolname IN ({roles}) LOOP
            EXECUTE format('{statement}', role_name);
        END LOOP;
    END $$;
    """


def upgrade() -> None:
    op.execute(f"REVOKE ALL ON {TABLE} FROM PUBLIC")
    op.execute(_for_existing_roles(f"REVOKE ALL ON {TABLE} FROM %I"))


def downgrade() -> None:
    op.execute(_for_existing_roles(f"GRANT ALL ON {TABLE} TO %I"))
