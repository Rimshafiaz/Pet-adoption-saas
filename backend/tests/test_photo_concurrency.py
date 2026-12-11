import threading
import uuid
from collections.abc import Iterator
from dataclasses import dataclass

import pytest
from sqlalchemy import Engine, delete, insert, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.application.ports import StoredPhoto
from app.application.services.photos import PhotoService
from app.domain.entities.pet import MAX_PHOTOS
from app.domain.exceptions import PhotoLimitReachedError
from app.infrastructure.persistence.repositories import (
    SqlAlchemyPetRepository,
    SqlAlchemyPhotoRepository,
)
from app.infrastructure.persistence.tables import pet_photos, pets, shelters
from tests.committed_fixtures import (
    TIMEOUT_SECONDS,
    add_committed_accounts,
    delete_committed_accounts,
    race,
)
from tests.db_guard import is_disposable_database

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 16
SEED_MISSING = (
    "The photo concurrency test needs 1 shelter account on this non-disposable "
    "database. Seed it with `uv run python -m scripts.seed`, or run the suite "
    "against the Docker test database."
)


@dataclass
class TemporaryPet:
    shelter_id: uuid.UUID
    pet_id: uuid.UUID


class RacingStorage:
    def __init__(self, uploads: int) -> None:
        self.both_uploaded = threading.Barrier(uploads, timeout=TIMEOUT_SECONDS)
        self.lock = threading.Lock()
        self.uploaded: list[str] = []
        self.deleted: list[str] = []

    def upload(self, content: bytes, key: str) -> StoredPhoto:
        public_id = f"pet-adoption/test/{key}"
        with self.lock:
            self.uploaded.append(public_id)
        self.both_uploaded.wait()
        return StoredPhoto(
            url=f"https://res.cloudinary.com/demo/image/upload/v1/{key}.jpg",
            public_id=public_id,
        )

    def delete(self, public_id: str) -> None:
        with self.lock:
            self.deleted.append(public_id)


def _cleanup(
    engine: Engine, pet_id: uuid.UUID, created_accounts: list[uuid.UUID]
) -> None:
    try:
        with engine.begin() as connection:
            connection.execute(delete(pet_photos).where(pet_photos.c.pet_id == pet_id))
            connection.execute(delete(pets).where(pets.c.id == pet_id))
            delete_committed_accounts(connection, created_accounts)
    except SQLAlchemyError as exc:
        raise RuntimeError(
            "Photo concurrency fixture cleanup failed; remove manually: "
            f"pet {pet_id} and its photos, created accounts {created_accounts}"
        ) from exc


@pytest.fixture
def pet_with_one_free_slot(test_engine: Engine) -> Iterator[TemporaryPet]:
    with test_engine.connect() as connection:
        disposable = is_disposable_database(connection)

    pet_id = uuid.uuid4()
    created_accounts: list[uuid.UUID] = []

    with Session(test_engine) as session, session.begin():
        if disposable:
            shelter_id = uuid.uuid4()
            add_committed_accounts(session, shelter_id, [])
        else:
            existing = session.scalar(select(shelters.c.user_id).limit(1))
            if existing is None:
                pytest.fail(SEED_MISSING)
            shelter_id = existing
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
            insert(pet_photos),
            [
                {
                    "pet_id": pet_id,
                    "url": f"https://res.cloudinary.com/demo/image/upload/v1/{n}.jpg",
                    "cloudinary_public_id": f"pet-adoption/test/pets/{pet_id}/{n}",
                    "is_primary": n == 0,
                }
                for n in range(MAX_PHOTOS - 1)
            ],
        )
    if disposable:
        created_accounts = [shelter_id]

    try:
        yield TemporaryPet(shelter_id, pet_id)
    finally:
        _cleanup(test_engine, pet_id, created_accounts)


def test_two_uploads_racing_for_the_last_slot_store_exactly_one(
    test_engine, pet_with_one_free_slot
):
    target = pet_with_one_free_slot
    storage = RacingStorage(uploads=2)

    def upload(session: Session) -> object:
        return PhotoService(
            SqlAlchemyPetRepository(session),
            SqlAlchemyPhotoRepository(session),
            storage,
            session,
        ).upload(target.shelter_id, target.pet_id, JPEG)

    outcomes = race(test_engine, upload, upload)

    assert sorted(map(type, outcomes), key=str) == sorted(
        [str, PhotoLimitReachedError], key=str
    )
    with test_engine.connect() as connection:
        stored = dict(
            connection.execute(
                select(
                    pet_photos.c.cloudinary_public_id, pet_photos.c.is_primary
                ).where(pet_photos.c.pet_id == target.pet_id)
            ).all()
        )
    assert len(stored) == MAX_PHOTOS
    assert sum(stored.values()) == 1
    assert len(storage.uploaded) == 2
    (loser,) = storage.deleted
    (winner,) = set(storage.uploaded) - {loser}
    assert winner in stored and stored[winner] is False
    assert loser not in stored
