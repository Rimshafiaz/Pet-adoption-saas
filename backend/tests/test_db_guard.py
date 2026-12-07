import pytest
from sqlalchemy.exc import OperationalError

from tests.db_guard import (
    DISPOSABLE_PURPOSE,
    UnapprovedTestDatabaseError,
    check_configuration,
    check_server,
    is_disposable_database,
    target_of,
)

URL = "postgresql+psycopg://postgres.abc:secret@db.example.com:6543/postgres"
TARGET = "postgres.abc@db.example.com:6543/postgres"


def test_target_excludes_password_and_defaults_port():
    assert target_of(URL) == TARGET
    assert "secret" not in target_of(URL)
    assert target_of("postgresql://u:p@localhost/test") == "u@localhost:5432/test"


def test_matching_approved_target_is_accepted():
    check_configuration(URL, TARGET, "development")
    check_configuration(URL, f"  {TARGET}\n", "test")


@pytest.mark.parametrize(
    ("approved", "env"),
    [
        (TARGET, "production"),
        (None, "development"),
        ("", "development"),
        ("postgres.abc@db.example.com:6543/other", "development"),
        ("postgres.xyz@db.example.com:6543/postgres", "development"),
        ("postgres.abc@prod.example.com:6543/postgres", "development"),
        ("postgres.abc@db.example.com:5432/postgres", "development"),
    ],
)
def test_unapproved_configuration_is_refused(approved, env):
    with pytest.raises(UnapprovedTestDatabaseError):
        check_configuration(URL, approved, env)


@pytest.mark.parametrize(
    ("database", "user"), [("postgres", "postgres"), ("postgres", "postgres.abc")]
)
def test_server_matching_url_is_accepted(database, user):
    check_server(URL, database, user)


@pytest.mark.parametrize(
    ("database", "user"), [("other", "postgres"), ("postgres", "app_user")]
)
def test_server_not_matching_url_is_refused(database, user):
    with pytest.raises(UnapprovedTestDatabaseError):
        check_server(URL, database, user)


class FakeConnection:
    def __init__(self, table: str | None | Exception, purposes: list[str] | Exception):
        self.table = table
        self.purposes = purposes

    def scalar(self, statement):
        if isinstance(self.table, Exception):
            raise self.table
        return self.table

    def scalars(self, statement):
        if isinstance(self.purposes, Exception):
            raise self.purposes
        return iter(self.purposes)


def test_database_without_marker_table_is_not_disposable():
    assert is_disposable_database(FakeConnection(None, [])) is False


def test_valid_marker_makes_database_disposable():
    connection = FakeConnection(
        "test_support.disposable_database", [DISPOSABLE_PURPOSE]
    )
    assert is_disposable_database(connection) is True


@pytest.mark.parametrize(
    "purposes",
    [[], ["something-else"], [DISPOSABLE_PURPOSE, DISPOSABLE_PURPOSE]],
)
def test_invalid_marker_is_refused(purposes):
    connection = FakeConnection("test_support.disposable_database", purposes)
    with pytest.raises(UnapprovedTestDatabaseError):
        is_disposable_database(connection)


def test_marker_database_errors_propagate():
    error = OperationalError("SELECT", {}, Exception("connection lost"))
    connection = FakeConnection("test_support.disposable_database", error)
    with pytest.raises(OperationalError):
        is_disposable_database(connection)


def test_marker_lookup_errors_propagate_unchanged():
    error = OperationalError("SELECT", {}, Exception("connection lost"))
    with pytest.raises(OperationalError) as raised:
        is_disposable_database(FakeConnection(error, []))
    assert raised.value is error
