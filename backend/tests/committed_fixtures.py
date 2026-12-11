import threading
import uuid
from collections.abc import Callable

from sqlalchemy import Connection, Engine, delete, insert, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.domain.entities.user import Shelter, User
from app.domain.enums.users import UserRole
from app.domain.exceptions import AppError
from app.infrastructure.persistence.tables import auth_users, shelters, users

TIMEOUT_SECONDS = 30


def committed_account(user_id: uuid.UUID, role: UserRole) -> User:
    return User(
        id=user_id,
        email=f"{user_id}@example.test",
        display_name=f"Concurrency test {role.value}",
        role=role,
        shelter=Shelter(city="Concurrency") if role == UserRole.SHELTER else None,
    )


def add_committed_accounts(
    session: Session, shelter_id: uuid.UUID, adopter_ids: list[uuid.UUID]
) -> None:
    account_ids = [shelter_id, *adopter_ids]
    session.execute(insert(auth_users), [{"id": i} for i in account_ids])
    session.add(committed_account(shelter_id, UserRole.SHELTER))
    session.add_all(committed_account(i, UserRole.ADOPTER) for i in adopter_ids)
    session.flush()


def delete_committed_accounts(
    connection: Connection, created_accounts: list[uuid.UUID]
) -> None:
    if created_accounts:
        connection.execute(
            delete(shelters).where(shelters.c.user_id.in_(created_accounts))
        )
        connection.execute(delete(users).where(users.c.id.in_(created_accounts)))
        connection.execute(
            delete(auth_users).where(auth_users.c.id.in_(created_accounts))
        )


def race(engine: Engine, *actions: Callable[[Session], object]) -> list[object]:
    barrier = threading.Barrier(len(actions), timeout=TIMEOUT_SECONDS)
    outcomes: list[object] = [None] * len(actions)

    def run(index: int, action: Callable[[Session], object]) -> None:
        with Session(engine, expire_on_commit=False) as session:
            session.execute(text("SET LOCAL lock_timeout = '10s'"))
            barrier.wait()
            try:
                action(session)
                outcomes[index] = "ok"
            except (AppError, SQLAlchemyError) as exc:
                outcomes[index] = exc

    threads = [
        threading.Thread(target=run, args=(index, action))
        for index, action in enumerate(actions)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(TIMEOUT_SECONDS)
    assert not any(thread.is_alive() for thread in threads), "race did not finish"
    return outcomes
