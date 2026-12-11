import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_pet_service
from app.application.ports import StoredPhoto
from app.application.schemas.pet import PetCreate
from app.application.services.photos import PhotoService
from app.infrastructure.persistence.repositories import (
    SqlAlchemyPetRepository,
    SqlAlchemyPhotoRepository,
)
from app.infrastructure.persistence.tables import pet_photos
from app.infrastructure.photo_storage import UnconfiguredPhotoStorage

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 16
START = datetime(2026, 12, 1, tzinfo=UTC)


class RecordingStorage:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.deleted: list[tuple[str, bool]] = []

    def upload(self, content: bytes, key: str) -> StoredPhoto:
        return StoredPhoto(
            url=f"https://res.cloudinary.com/demo/image/upload/v1/{key}.jpg",
            public_id=f"pet-adoption/test/{key}",
        )

    def delete(self, public_id: str) -> None:
        row_exists = self.db.scalar(
            select(pet_photos.c.id).where(
                pet_photos.c.cloudinary_public_id == public_id
            )
        )
        self.deleted.append((public_id, row_exists is not None))


@pytest.fixture
def shelter(make_shelter) -> uuid.UUID:
    return make_shelter()


@pytest.fixture
def pet_id(db: Session, shelter: uuid.UUID) -> uuid.UUID:
    pet = get_pet_service(db).create(
        shelter, PetCreate(name="Bella", species="dog", sex="female", size="medium")
    )
    return pet.id


@pytest.fixture
def storage(db: Session) -> RecordingStorage:
    return RecordingStorage(db)


def service(db: Session, storage) -> PhotoService:
    return PhotoService(
        SqlAlchemyPetRepository(db), SqlAlchemyPhotoRepository(db), storage, db
    )


def insert_photo(
    db: Session,
    pet_id: uuid.UUID,
    minutes: int,
    *,
    photo_id: uuid.UUID | None = None,
    is_primary: bool = False,
) -> uuid.UUID:
    photo_id = photo_id or uuid.uuid4()
    db.execute(
        insert(pet_photos).values(
            id=photo_id,
            pet_id=pet_id,
            url=f"https://res.cloudinary.com/demo/image/upload/v1/{photo_id}.jpg",
            cloudinary_public_id=f"pet-adoption/test/pets/{pet_id}/{photo_id.hex}",
            is_primary=is_primary,
            created_at=START + timedelta(minutes=minutes),
        )
    )
    db.commit()
    return photo_id


def rows(db: Session, pet_id: uuid.UUID) -> dict[uuid.UUID, bool]:
    db.expire_all()
    return dict(
        db.execute(
            select(pet_photos.c.id, pet_photos.c.is_primary).where(
                pet_photos.c.pet_id == pet_id
            )
        ).all()
    )


def test_upload_saves_the_first_photo_as_primary(db, shelter, pet_id, storage):
    photo = service(db, storage).upload(shelter, pet_id, JPEG)
    second = service(db, storage).upload(shelter, pet_id, JPEG)

    assert rows(db, pet_id) == {photo.id: True, second.id: False}
    assert photo.created_at is not None
    assert photo.cloudinary_public_id.startswith(f"pet-adoption/test/pets/{pet_id}/")


@pytest.mark.parametrize("target_sorts_first", [True, False])
def test_set_primary_swaps_without_violating_the_index(
    db, shelter, pet_id, storage, target_sorts_first
):
    low, high = sorted([uuid.uuid4(), uuid.uuid4()])
    target, current = (low, high) if target_sorts_first else (high, low)
    insert_photo(db, pet_id, 0, photo_id=current, is_primary=True)
    insert_photo(db, pet_id, 1, photo_id=target)

    service(db, storage).set_primary(shelter, pet_id, target)

    assert rows(db, pet_id) == {target: True, current: False}


def test_deleting_the_primary_promotes_the_earliest_then_deletes_from_storage(
    db, shelter, pet_id, storage
):
    low, high = sorted([uuid.uuid4(), uuid.uuid4()])
    primary = insert_photo(db, pet_id, 0, is_primary=True)
    insert_photo(db, pet_id, 10, photo_id=high)
    insert_photo(db, pet_id, 10, photo_id=low)
    public_id = f"pet-adoption/test/pets/{pet_id}/{primary.hex}"

    service(db, storage).delete(shelter, pet_id, primary)

    assert rows(db, pet_id) == {low: True, high: False}
    assert storage.deleted == [(public_id, False)]


def test_deleting_a_non_primary_photo_keeps_the_primary(db, shelter, pet_id, storage):
    primary = insert_photo(db, pet_id, 0, is_primary=True)
    other = insert_photo(db, pet_id, 1)

    service(db, storage).delete(shelter, pet_id, other)

    assert rows(db, pet_id) == {primary: True}


def test_delete_without_storage_configuration_still_removes_the_row(
    db, shelter, pet_id, caplog
):
    primary = insert_photo(db, pet_id, 0, is_primary=True)
    other = insert_photo(db, pet_id, 1)

    service(db, UnconfiguredPhotoStorage()).delete(shelter, pet_id, primary)

    assert rows(db, pet_id) == {other: True}
    assert primary.hex in caplog.text
