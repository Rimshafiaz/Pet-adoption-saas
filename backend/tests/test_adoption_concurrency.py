import threading
import uuid
from collections.abc import Callable, Iterator
from dataclasses import dataclass

import pytest
from sqlalchemy import Engine, delete, insert, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.dependencies import get_adoption_service, get_pet_service
from app.application.services.adoption import AdoptionService
from app.domain.entities.user import Shelter, User
from app.domain.enums.users import UserRole
from app.domain.exceptions import (
    AppError,
    InvalidApplicationTransitionError,
    PetNotArchivableError,
    PetNotAvailableError,
    PetNotReservedError,
)
from app.infrastructure.persistence.tables import (
    adoption_applications,
    auth_users,
    pets,
    shelters,
    users,
)
from tests.db_guard import is_disposable_database

TIMEOUT_SECONDS = 30


@dataclass
class TemporaryAdoption:
    shelter_id: uuid.UUID
    pet_id: uuid.UUID
    adopter_ids: list[uuid.UUID]
    application_ids: list[uuid.UUID]


SEED_MISSING = (
    "Concurrency tests need 1 shelter and 2 adopter accounts on this "
    "non-disposable database. Seed it with `uv run python -m scripts.seed`, "
    "or run the suite against the Docker test database."
)


def _test_account(user_id: uuid.UUID, role: UserRole) -> User:
    return User(
        id=user_id,
        email=f"{user_id}@example.test",
        display_name=f"Concurrency test {role.value}",
        role=role,
        shelter=Shelter(city="Concurrency") if role == UserRole.SHELTER else None,
    )


def _insert_adoption(
    session: Session,
    shelter_id: uuid.UUID,
    pet_id: uuid.UUID,
    adopter_ids: list[uuid.UUID],
    application_ids: list[uuid.UUID],
) -> None:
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
    session.execute(
        insert(adoption_applications),
        [
            {
                "id": application_id,
                "pet_id": pet_id,
                "applicant_id": adopter_id,
                "housing_type": "house",
            }
            for application_id, adopter_id in zip(
                application_ids, adopter_ids, strict=True
            )
        ],
    )


def _cleanup(
    engine: Engine,
    pet_id: uuid.UUID,
    application_ids: list[uuid.UUID],
    created_accounts: list[uuid.UUID],
) -> None:
    try:
        with engine.begin() as connection:
            connection.execute(
                delete(adoption_applications).where(
                    adoption_applications.c.pet_id == pet_id
                )
            )
            connection.execute(delete(pets).where(pets.c.id == pet_id))
            if created_accounts:
                connection.execute(
                    delete(shelters).where(shelters.c.user_id.in_(created_accounts))
                )
                connection.execute(
                    delete(users).where(users.c.id.in_(created_accounts))
                )
                connection.execute(
                    delete(auth_users).where(auth_users.c.id.in_(created_accounts))
                )
    except SQLAlchemyError as exc:
        raise RuntimeError(
            "Concurrency fixture cleanup failed; remove manually: "
            f"pet {pet_id}, applications {application_ids}, "
            f"created accounts {created_accounts}"
        ) from exc


@pytest.fixture
def temporary_adoption(test_engine: Engine) -> Iterator[TemporaryAdoption]:
    with test_engine.connect() as connection:
        disposable = is_disposable_database(connection)

    pet_id = uuid.uuid4()
    application_ids = [uuid.uuid4(), uuid.uuid4()]
    created_accounts: list[uuid.UUID] = []

    if disposable:
        account_ids = [uuid.uuid4() for _ in range(3)]
        shelter_id, *adopter_ids = account_ids
        with Session(test_engine) as session, session.begin():
            session.execute(insert(auth_users), [{"id": i} for i in account_ids])
            session.add(_test_account(shelter_id, UserRole.SHELTER))
            session.add_all(_test_account(i, UserRole.ADOPTER) for i in adopter_ids)
            session.flush()
            _insert_adoption(session, shelter_id, pet_id, adopter_ids, application_ids)
        created_accounts = account_ids
    else:
        with test_engine.connect() as connection:
            existing_shelter = connection.scalar(select(shelters.c.user_id).limit(1))
            adopter_ids = list(
                connection.scalars(
                    select(users.c.id).where(users.c.role == "adopter").limit(2)
                )
            )
        if existing_shelter is None or len(adopter_ids) < 2:
            pytest.fail(SEED_MISSING)
        shelter_id = existing_shelter
        with Session(test_engine) as session, session.begin():
            _insert_adoption(session, shelter_id, pet_id, adopter_ids, application_ids)

    try:
        yield TemporaryAdoption(shelter_id, pet_id, adopter_ids, application_ids)
    finally:
        _cleanup(test_engine, pet_id, application_ids, created_accounts)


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


def state(engine: Engine, adoption: TemporaryAdoption) -> tuple[str, list[str]]:
    with engine.connect() as connection:
        pet_status = connection.scalar(
            select(pets.c.status).where(pets.c.id == adoption.pet_id)
        )
        statuses = [
            connection.scalar(
                select(adoption_applications.c.status).where(
                    adoption_applications.c.id == application_id
                )
            )
            for application_id in adoption.application_ids
        ]
    return pet_status, statuses


def adoption_service(session: Session) -> AdoptionService:
    return get_adoption_service(session)


def test_concurrent_approvals_reserve_the_pet_exactly_once(
    test_engine, temporary_adoption
):
    adoption = temporary_adoption
    first, second = adoption.application_ids

    outcomes = race(
        test_engine,
        lambda s: adoption_service(s).approve(adoption.shelter_id, first, None),
        lambda s: adoption_service(s).approve(adoption.shelter_id, second, None),
    )

    assert sorted(map(type, outcomes), key=str) == sorted(
        [str, PetNotAvailableError], key=str
    )
    pet_status, statuses = state(test_engine, adoption)
    assert pet_status == "reserved"
    assert sorted(statuses) == ["approved", "pending"]


def test_concurrent_withdrawal_and_completion_leave_a_consistent_state(
    test_engine, temporary_adoption
):
    adoption = temporary_adoption
    approved = adoption.application_ids[0]
    with Session(test_engine, expire_on_commit=False) as session:
        adoption_service(session).approve(adoption.shelter_id, approved, None)

    outcomes = race(
        test_engine,
        lambda s: adoption_service(s).withdraw(adoption.adopter_ids[0], approved),
        lambda s: adoption_service(s).complete_adoption(
            adoption.shelter_id, adoption.pet_id
        ),
    )

    withdrawn, completed = outcomes
    pet_status, statuses = state(test_engine, adoption)
    if withdrawn == "ok":
        assert isinstance(completed, PetNotReservedError)
        assert (pet_status, statuses) == ("available", ["withdrawn", "pending"])
    else:
        assert completed == "ok"
        assert isinstance(withdrawn, InvalidApplicationTransitionError)
        assert (pet_status, statuses) == ("adopted", ["approved", "rejected"])


def test_concurrent_archival_and_approval_leave_a_consistent_state(
    test_engine, temporary_adoption
):
    adoption = temporary_adoption
    application = adoption.application_ids[0]

    outcomes = race(
        test_engine,
        lambda s: get_pet_service(s).archive(adoption.shelter_id, adoption.pet_id),
        lambda s: adoption_service(s).approve(adoption.shelter_id, application, None),
    )

    archived, approved = outcomes
    pet_status, statuses = state(test_engine, adoption)
    if archived == "ok":
        assert isinstance(
            approved, PetNotAvailableError | InvalidApplicationTransitionError
        )
        assert (pet_status, statuses) == ("archived", ["rejected", "rejected"])
    else:
        assert approved == "ok"
        assert isinstance(archived, PetNotArchivableError)
        assert (pet_status, statuses) == ("reserved", ["approved", "pending"])
