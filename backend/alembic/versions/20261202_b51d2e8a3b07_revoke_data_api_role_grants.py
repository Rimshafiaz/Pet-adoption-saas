"""revoke data api role grants

Revision ID: b51d2e8a3b07
Revises: 7db3d3dd6f84
Create Date: 2026-12-02 01:18:57.423072

"""

from collections.abc import Sequence

from alembic import op

revision: str = "b51d2e8a3b07"
down_revision: str | Sequence[str] | None = "7db3d3dd6f84"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APPLICATION_TABLES = (
    "users",
    "shelters",
    "pets",
    "pet_photos",
    "vaccinations",
    "health_checkups",
    "adoption_applications",
    "favourites",
)
DATA_API_ROLES = ("anon", "authenticated")


def _for_existing_roles(statement: str) -> str:
    tables = ", ".join(f"public.{table}" for table in APPLICATION_TABLES)
    roles = ", ".join(f"'{role}'" for role in DATA_API_ROLES)
    return f"""
    DO $$
    DECLARE role_name text;
    BEGIN
        FOR role_name IN SELECT rolname FROM pg_roles WHERE rolname IN ({roles}) LOOP
            EXECUTE format('{statement}', role_name);
        END LOOP;
    END $$;
    """.replace("{tables}", tables)


def upgrade() -> None:
    tables = ", ".join(f"public.{table}" for table in APPLICATION_TABLES)
    op.execute(f"REVOKE ALL ON {tables} FROM PUBLIC")
    op.execute(_for_existing_roles("REVOKE ALL ON {tables} FROM %I"))


def downgrade() -> None:
    op.execute(_for_existing_roles("GRANT ALL ON {tables} TO %I"))
