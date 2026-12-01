import os
import uuid
from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

os.environ["SUPABASE_URL"] = "https://test-project.supabase.co"
os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg://test:test@localhost:5432/test"
)

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")


@pytest.fixture(scope="session")
def test_engine():
    if not TEST_DATABASE_URL:
        pytest.skip("TEST_DATABASE_URL is not set")
    engine = create_engine(TEST_DATABASE_URL)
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


@pytest.fixture
def make_shelter(db: Session):
    def create(name: str = "Test Shelter") -> uuid.UUID:
        from app.models import Shelter, User
        from app.models.user import UserRole

        user_id = uuid.uuid4()
        db.add(
            User(
                id=user_id,
                email=f"{user_id}@example.test",
                display_name=name,
                role=UserRole.SHELTER,
                shelter=Shelter(city="Leeds"),
            )
        )
        db.flush()
        return user_id

    return create
