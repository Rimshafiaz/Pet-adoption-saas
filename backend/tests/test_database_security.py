from collections.abc import Iterator

import pytest
from sqlalchemy import Connection, Engine, text

APPLICATION_TABLES = (
    "adoption_applications",
    "favourites",
    "health_checkups",
    "pet_photos",
    "pets",
    "shelters",
    "users",
    "vaccinations",
)
NON_APPLICATION_TABLES = ("alembic_version",)
PRIVILEGE_CHECKED_TABLES = (*APPLICATION_TABLES, *NON_APPLICATION_TABLES)
DATA_API_ROLES = ("anon", "authenticated")
TABLE_PRIVILEGES = (
    "SELECT",
    "INSERT",
    "UPDATE",
    "DELETE",
    "TRUNCATE",
    "REFERENCES",
    "TRIGGER",
)


@pytest.fixture
def read_only(test_engine: Engine) -> Iterator[Connection]:
    with test_engine.connect() as connection:
        connection.execute(text("BEGIN TRANSACTION READ ONLY"))
        try:
            yield connection
        finally:
            connection.execute(text("ROLLBACK"))


def test_every_public_table_is_classified(read_only):
    tables = set(
        read_only.scalars(
            text(
                "SELECT c.relname FROM pg_class c "
                "JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p', 'v', 'm', 'f')"
            )
        )
    )
    assert tables == {*APPLICATION_TABLES, *NON_APPLICATION_TABLES}


@pytest.mark.parametrize("table", APPLICATION_TABLES)
def test_row_level_security_is_enabled_without_policies(read_only, table):
    enabled, policies = read_only.execute(
        text(
            "SELECT c.relrowsecurity, "
            "(SELECT count(*) FROM pg_policy p WHERE p.polrelid = c.oid) "
            "FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
            "WHERE n.nspname = 'public' AND c.relname = :table"
        ),
        {"table": table},
    ).one()
    assert (enabled, policies) == (True, 0)


@pytest.mark.parametrize("role", DATA_API_ROLES)
def test_data_api_role_exists(read_only, role):
    assert read_only.scalar(
        text("SELECT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :role)"),
        {"role": role},
    ), f"role {role} is missing, so its privileges cannot be verified"


@pytest.mark.parametrize("role", DATA_API_ROLES)
@pytest.mark.parametrize("table", PRIVILEGE_CHECKED_TABLES)
def test_data_api_roles_have_no_table_or_column_privileges(read_only, role, table):
    granted = {
        privilege: read_only.scalar(
            text(
                "SELECT has_table_privilege(:role, :table, :privilege) "
                "OR (:privilege IN ('SELECT', 'INSERT', 'UPDATE', 'REFERENCES') "
                "AND has_any_column_privilege(:role, :table, :privilege))"
            ),
            {"role": role, "table": f"public.{table}", "privilege": privilege},
        )
        for privilege in TABLE_PRIVILEGES
    }
    assert not any(granted.values()), granted
