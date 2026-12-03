import pytest

from tests.db_guard import (
    UnapprovedTestDatabaseError,
    check_configuration,
    check_server,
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
