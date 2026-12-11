import threading
import time
import uuid
from collections.abc import Iterator
from dataclasses import dataclass

import pytest
from fastapi import Request
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, event, func, insert, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.auth import get_token_claims
from app.infrastructure.persistence.database import get_db
from app.infrastructure.persistence.tables import favourites, pets, shelters, users
from app.infrastructure.security import TokenClaims
from app.main import app
from tests.committed_fixtures import (
    TIMEOUT_SECONDS,
    add_committed_accounts,
    delete_committed_accounts,
    race,
)
from tests.db_guard import is_disposable_database

SEED_MISSING = (
    "The favourite concurrency test needs 1 shelter and 1 adopter account on "
    "this non-disposable database. Seed it with `uv run python -m scripts.seed`, "
    "or run the suite against the Docker test database."
)
RACE_HEADER = "x-race-request"


@dataclass
class TemporaryPet:
    adopter_id: uuid.UUID
    pet_id: uuid.UUID


def _cleanup(
    engine: Engine, pet_id: uuid.UUID, created_accounts: list[uuid.UUID]
) -> None:
    try:
        with engine.begin() as connection:
            connection.execute(delete(favourites).where(favourites.c.pet_id == pet_id))
            connection.execute(delete(pets).where(pets.c.id == pet_id))
            delete_committed_accounts(connection, created_accounts)
    except SQLAlchemyError as exc:
        raise RuntimeError(
            "Favourite concurrency cleanup failed; remove manually: "
            f"pet {pet_id}, created accounts {created_accounts}"
        ) from exc


@pytest.fixture
def temporary_pet(test_engine: Engine) -> Iterator[TemporaryPet]:
    with test_engine.connect() as connection:
        disposable = is_disposable_database(connection)

    pet_id = uuid.uuid4()
    created_accounts: list[uuid.UUID] = []

    with Session(test_engine) as session, session.begin():
        if disposable:
            shelter_id, adopter_id = uuid.uuid4(), uuid.uuid4()
            add_committed_accounts(session, shelter_id, [adopter_id])
        else:
            shelter = session.scalar(select(shelters.c.user_id).limit(1))
            adopter = session.scalar(
                select(users.c.id).where(users.c.role == "adopter").limit(1)
            )
            if shelter is None or adopter is None:
                pytest.fail(SEED_MISSING)
            shelter_id, adopter_id = shelter, adopter
        session.execute(
            insert(pets).values(
                id=pet_id,
                shelter_id=shelter_id,
                name=f"Concurrency test {pet_id}",
                species="dog",
                sex="male",
                size="small",
            )
        )
    if disposable:
        created_accounts = [shelter_id, adopter_id]

    try:
        yield TemporaryPet(adopter_id, pet_id)
    finally:
        _cleanup(test_engine, pet_id, created_accounts)


class ConflictWait:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self.pids: dict[int, int] = {}
        self.first_committer = threading.Lock()
        self.observed = False

    def hold_first_commit(self, index: int, session: Session) -> None:
        self.pids[index] = session.scalar(text("SELECT pg_backend_pid()"))

        def before_commit(_session: Session) -> None:
            if not self.first_committer.acquire(blocking=False):
                return
            deadline = time.monotonic() + TIMEOUT_SECONDS / 3
            while len(self.pids) < 2 and time.monotonic() < deadline:
                time.sleep(0.01)
            others = [pid for i, pid in self.pids.items() if i != index]
            if not others:
                return
            (other,) = others
            with self.engine.connect() as monitor:
                while time.monotonic() < deadline:
                    waiting = monitor.scalar(
                        text(
                            "SELECT wait_event_type FROM pg_stat_activity "
                            "WHERE pid = :pid"
                        ),
                        {"pid": other},
                    )
                    if waiting == "Lock":
                        self.observed = True
                        return
                    time.sleep(0.02)

        event.listen(session, "before_commit", before_commit)


def test_two_simultaneous_puts_both_succeed_and_store_one_row(
    test_engine, temporary_pet
):
    target = temporary_pet
    sessions: dict[str, Session] = {}
    statuses: dict[int, int] = {}
    conflict = ConflictWait(test_engine)

    def race_session(request: Request) -> Iterator[Session]:
        yield sessions[request.headers[RACE_HEADER]]

    def put(index: int):
        def action(session: Session) -> None:
            sessions[str(index)] = session
            conflict.hold_first_commit(index, session)
            response = TestClient(app).put(
                f"/pets/{target.pet_id}/favourite", headers={RACE_HEADER: str(index)}
            )
            statuses[index] = response.status_code

        return action

    app.dependency_overrides[get_db] = race_session
    app.dependency_overrides[get_token_claims] = lambda: TokenClaims(
        user_id=target.adopter_id, email=None
    )
    try:
        outcomes = race(test_engine, put(0), put(1))
    finally:
        app.dependency_overrides.clear()

    assert outcomes == ["ok", "ok"]
    assert statuses == {0: 204, 1: 204}
    assert conflict.observed, "the second INSERT never waited on the first"
    with test_engine.connect() as connection:
        rows = connection.scalar(
            select(func.count())
            .select_from(favourites)
            .where(
                favourites.c.user_id == target.adopter_id,
                favourites.c.pet_id == target.pet_id,
            )
        )
    assert rows == 1
