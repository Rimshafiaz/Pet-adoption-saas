from sqlalchemy.engine import make_url


class UnapprovedTestDatabaseError(Exception):
    pass


def target_of(url: str) -> str:
    parsed = make_url(url)
    return f"{parsed.username}@{parsed.host}:{parsed.port or 5432}/{parsed.database}"


def check_configuration(test_url: str, approved_target: str | None, env: str) -> None:
    if env == "production":
        raise UnapprovedTestDatabaseError("ENV is production")
    if not approved_target:
        raise UnapprovedTestDatabaseError("TEST_DATABASE_APPROVED_TARGET is not set")
    if target_of(test_url) != approved_target.strip():
        raise UnapprovedTestDatabaseError(
            "TEST_DATABASE_URL does not match TEST_DATABASE_APPROVED_TARGET"
        )


def check_server(test_url: str, current_database: str, current_user: str) -> None:
    parsed = make_url(test_url)
    pooled_user = (parsed.username or "").startswith(f"{current_user}.")
    if current_database != parsed.database or (
        parsed.username != current_user and not pooled_user
    ):
        raise UnapprovedTestDatabaseError(
            "Connected server does not match the approved target"
        )
