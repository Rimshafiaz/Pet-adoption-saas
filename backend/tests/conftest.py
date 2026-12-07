import os
import uuid
from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.infrastructure.persistence.mapping import start_mappers

start_mappers()

os.environ["SUPABASE_URL"] = "https://test-project.supabase.co"
os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg://test:test@localhost:5432/test"
)

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")


@pytest.fixture(scope="session")
def test_engine():
    from app.infrastructure.config import get_settings
    from tests.db_guard import (
        UnapprovedTestDatabaseError,
        check_configuration,
        check_server,
    )

    if not TEST_DATABASE_URL:
        pytest.skip("TEST_DATABASE_URL is not set")
    engine = create_engine(TEST_DATABASE_URL)
    try:
        check_configuration(
            TEST_DATABASE_URL,
            os.environ.get("TEST_DATABASE_APPROVED_TARGET"),
            get_settings().env,
        )
        with engine.connect() as connection:
            database, user = connection.execute(
                text("SELECT current_database(), current_user")
            ).one()
        check_server(TEST_DATABASE_URL, database, user)
    except UnapprovedTestDatabaseError as exc:
        engine.dispose()
        pytest.exit(f"Refusing to run database tests: {exc}", returncode=2)
    yield engine
    engine.dispose()


@pytest.fixture
def db(test_engine) -> Iterator[Session]:
    connection = test_engine.connect()
    transaction = connection.begin()
    connection.execute(text("ALTER TABLE users DROP CONSTRAINT fk_users_id_users"))
    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        expire_on_commit=False,
    )
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


def _add_user(db: Session, role: str, name: str) -> uuid.UUID:
    from app.domain.entities.user import Shelter, User
    from app.domain.enums.users import UserRole

    user_id = uuid.uuid4()
    user = User(
        id=user_id,
        email=f"{user_id}@example.test",
        display_name=name,
        role=UserRole(role),
        shelter=Shelter(city="Leeds") if role == UserRole.SHELTER else None,
    )
    db.add(user)
    db.commit()
    return user_id


@pytest.fixture
def make_shelter(db: Session):
    return lambda name="Test Shelter": _add_user(db, "shelter", name)


@pytest.fixture
def make_adopter(db: Session):
    return lambda name="Test Adopter": _add_user(db, "adopter", name)


@pytest.fixture
def api(db: Session):
    from fastapi.testclient import TestClient

    from app.api.auth import get_token_claims
    from app.infrastructure.persistence.database import get_db
    from app.infrastructure.security import TokenClaims
    from app.main import app

    current = {}

    def login(user_id: uuid.UUID | None, email: str | None = None) -> None:
        current["claims"] = (
            TokenClaims(user_id=user_id, email=email) if user_id else None
        )

    def claims():
        if current.get("claims") is None:
            from fastapi import HTTPException

            raise HTTPException(401, "Not authenticated")
        return current["claims"]

    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_token_claims] = claims
    client = TestClient(app)
    client.login = login
    try:
        yield client
    finally:
        app.dependency_overrides.clear()
