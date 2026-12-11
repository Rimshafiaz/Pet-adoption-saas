import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import event, insert, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_pet_service
from app.application.schemas.pet import PetCreate
from app.domain.entities.pet import Pet
from app.domain.entities.photo import PetPhoto
from app.infrastructure.persistence.repositories import (
    SqlAlchemyPetRepository,
    SqlAlchemyPhotoRepository,
)
from app.infrastructure.persistence.tables import pet_photos

START = datetime(2026, 12, 1, tzinfo=UTC)
ONE_PRIMARY_INDEX = "uq_pet_photos_one_primary_per_pet"


@contextmanager
def recorded_statements(db: Session) -> Iterator[list[str]]:
    statements: list[str] = []

    def record(conn, cursor, statement, *args) -> None:
        if not statement.startswith(("SAVEPOINT", "RELEASE")):
            statements.append(" ".join(statement.split()))

    event.listen(db.get_bind(), "before_cursor_execute", record)
    try:
        yield statements
    finally:
        event.remove(db.get_bind(), "before_cursor_execute", record)


@pytest.fixture
def shelter(make_shelter) -> uuid.UUID:
    return make_shelter()


@pytest.fixture
def pet_id(db: Session, shelter: uuid.UUID) -> uuid.UUID:
    pet = get_pet_service(db).create(
        shelter, PetCreate(name="Bella", species="dog", sex="female", size="medium")
    )
    return pet.id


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
    return photo_id


def locked_pet(db: Session, shelter: uuid.UUID, pet_id: uuid.UUID) -> Pet:
    db.expire_all()
    pet = SqlAlchemyPetRepository(db).get_for_shelter(shelter, pet_id, lock=True)
    assert pet is not None
    return pet


def primary_rows(db: Session, pet_id: uuid.UUID) -> list[uuid.UUID]:
    return list(
        db.scalars(
            select(pet_photos.c.id).where(
                pet_photos.c.pet_id == pet_id, pet_photos.c.is_primary
            )
        )
    )


def photo_ids(db: Session, pet_id: uuid.UUID) -> set[uuid.UUID]:
    return set(db.scalars(select(pet_photos.c.id).where(pet_photos.c.pet_id == pet_id)))


def flush(db: Session) -> None:
    SqlAlchemyPhotoRepository(db).flush()


def test_new_photo_is_saved_with_generated_values_in_one_insert(db, shelter, pet_id):
    pet = locked_pet(db, shelter, pet_id)
    photo = PetPhoto(
        pet_id=pet_id,
        url="https://res.cloudinary.com/demo/image/upload/v1/new.jpg",
        cloudinary_public_id=f"pet-adoption/test/pets/{pet_id}/new",
    )
    pet.add_photo(photo)

    with recorded_statements(db) as statements:
        flush(db)

    assert len(statements) == 1, statements
    assert statements[0].startswith("INSERT INTO pet_photos")
    assert "RETURNING pet_photos.id, pet_photos.created_at" in statements[0]
    assert photo.id is not None and photo.created_at is not None
    assert primary_rows(db, pet_id) == [photo.id]

    reloaded = locked_pet(db, shelter, pet_id).photos
    assert [(p.id, p.url, p.cloudinary_public_id, p.is_primary) for p in reloaded] == [
        (photo.id, photo.url, photo.cloudinary_public_id, True)
    ]


def test_photos_load_primary_first_then_by_created_at_and_id(db, shelter, pet_id):
    low, high = sorted([uuid.uuid4(), uuid.uuid4()])
    primary = insert_photo(db, pet_id, 30, is_primary=True)
    earliest = insert_photo(db, pet_id, -10)
    insert_photo(db, pet_id, 0, photo_id=high)
    insert_photo(db, pet_id, 0, photo_id=low)

    photos = locked_pet(db, shelter, pet_id).photos

    assert [photo.id for photo in photos] == [primary, earliest, low, high]


def test_pet_row_is_locked_before_its_photos_are_loaded(db, shelter, pet_id):
    insert_photo(db, pet_id, 0, is_primary=True)
    db.expire_all()

    with recorded_statements(db) as statements:
        pet = SqlAlchemyPetRepository(db).get_for_shelter(shelter, pet_id, lock=True)
        assert pet is not None
        assert len(pet.photos) == 1

    assert len(statements) == 2, statements
    assert "FROM pets" in statements[0] and "FOR UPDATE" in statements[0]
    assert "FROM pet_photos" in statements[1]
    assert "FOR UPDATE" not in statements[1]


def test_photos_are_lazy_by_default(db, shelter, pet_id):
    insert_photo(db, pet_id, 0, is_primary=True)
    db.expire_all()

    with recorded_statements(db) as statements:
        SqlAlchemyPetRepository(db).get_for_shelter(shelter, pet_id)

    assert len(statements) == 1, statements
    assert "pet_photos" not in statements[0]


def test_removed_photo_is_deleted_by_the_orphan_cascade(db, shelter, pet_id):
    primary = insert_photo(db, pet_id, 0, is_primary=True)
    other = insert_photo(db, pet_id, 1)
    pet = locked_pet(db, shelter, pet_id)

    pet.remove_photo(pet.find_photo(other))
    flush(db)

    assert photo_ids(db, pet_id) == {primary}
    assert primary_rows(db, pet_id) == [primary]


def test_deleting_the_primary_then_flushing_allows_promoting_the_earliest(
    db, shelter, pet_id
):
    low, high = sorted([uuid.uuid4(), uuid.uuid4()])
    primary = insert_photo(db, pet_id, 0, is_primary=True)
    insert_photo(db, pet_id, 20)
    insert_photo(db, pet_id, 10, photo_id=high)
    insert_photo(db, pet_id, 10, photo_id=low)
    pet = locked_pet(db, shelter, pet_id)

    pet.remove_photo(pet.find_photo(primary))
    flush(db)
    promoted = pet.promote_earliest_photo()
    flush(db)

    assert promoted is not None and promoted.id == low
    assert primary_rows(db, pet_id) == [low]
    assert primary not in photo_ids(db, pet_id)


def test_promoting_before_the_deleted_primary_is_flushed_violates_the_index(
    db, shelter, pet_id
):
    primary = insert_photo(db, pet_id, 0, is_primary=True)
    insert_photo(db, pet_id, 10)
    pet = locked_pet(db, shelter, pet_id)

    pet.remove_photo(pet.find_photo(primary))
    pet.promote_earliest_photo()

    with pytest.raises(IntegrityError) as raised:
        flush(db)
    assert ONE_PRIMARY_INDEX in str(raised.value.orig)
    db.rollback()


@pytest.mark.parametrize("target_sorts_first", [True, False])
def test_primary_swap_demotes_and_flushes_before_promoting(
    db, shelter, pet_id, target_sorts_first
):
    low, high = sorted([uuid.uuid4(), uuid.uuid4()])
    target, current = (low, high) if target_sorts_first else (high, low)
    insert_photo(db, pet_id, 0, photo_id=current, is_primary=True)
    insert_photo(db, pet_id, 1, photo_id=target)
    pet = locked_pet(db, shelter, pet_id)

    demoted = pet.demote_primary_photo()
    flush(db)
    pet.promote_photo(pet.find_photo(target))
    flush(db)

    assert demoted is not None and demoted.id == current
    assert primary_rows(db, pet_id) == [target]


def test_primary_swap_without_an_intermediate_flush_violates_the_index(
    db, shelter, pet_id
):
    low, high = sorted([uuid.uuid4(), uuid.uuid4()])
    insert_photo(db, pet_id, 0, photo_id=high, is_primary=True)
    insert_photo(db, pet_id, 1, photo_id=low)
    pet = locked_pet(db, shelter, pet_id)

    pet.demote_primary_photo()
    pet.promote_photo(pet.find_photo(low))

    with pytest.raises(IntegrityError) as raised:
        flush(db)
    assert ONE_PRIMARY_INDEX in str(raised.value.orig)
    db.rollback()


def test_database_refuses_a_second_primary_photo(db, pet_id):
    insert_photo(db, pet_id, 0, is_primary=True)

    with pytest.raises(IntegrityError) as raised:
        insert_photo(db, pet_id, 1, is_primary=True)
    assert ONE_PRIMARY_INDEX in str(raised.value.orig)
    db.rollback()


def test_deleting_a_pet_leaves_unloaded_photos_to_the_database(db, shelter, pet_id):
    insert_photo(db, pet_id, 0, is_primary=True)
    insert_photo(db, pet_id, 1)
    db.expire_all()
    pet = SqlAlchemyPetRepository(db).get_for_shelter(shelter, pet_id)

    with recorded_statements(db) as statements:
        db.delete(pet)
        db.flush()

    assert not any("pet_photos" in statement for statement in statements), statements
    assert photo_ids(db, pet_id) == set()
