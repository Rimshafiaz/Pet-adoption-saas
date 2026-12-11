import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import event, insert, inspect, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_pet_service
from app.application.schemas.pet import PetCreate
from app.infrastructure.persistence.repositories import SqlAlchemyFavouriteRepository
from app.infrastructure.persistence.tables import favourites, pet_photos

START = datetime(2026, 12, 1, tzinfo=UTC)
NEW_PET = PetCreate(name="Bella", species="dog", sex="female", size="medium")


@pytest.fixture
def shelter(make_shelter) -> uuid.UUID:
    return make_shelter()


@pytest.fixture
def adopter(make_adopter) -> uuid.UUID:
    return make_adopter()


@pytest.fixture
def repo(db: Session) -> SqlAlchemyFavouriteRepository:
    return SqlAlchemyFavouriteRepository(db)


@pytest.fixture
def new_pet(db: Session, shelter: uuid.UUID):
    return lambda: get_pet_service(db).create(shelter, NEW_PET).id


def rows(db: Session, user_id: uuid.UUID) -> dict[uuid.UUID, datetime]:
    return dict(
        db.execute(
            select(favourites.c.pet_id, favourites.c.created_at).where(
                favourites.c.user_id == user_id
            )
        ).all()
    )


def set_created_at(db: Session, user_id, pet_id, minutes: int) -> None:
    db.execute(
        update(favourites)
        .where(favourites.c.user_id == user_id, favourites.c.pet_id == pet_id)
        .values(created_at=START + timedelta(minutes=minutes))
    )


def set_status(db: Session, pet_id, status: str) -> None:
    adopted_at = "now()" if status == "adopted" else "NULL"
    db.execute(
        text(f"UPDATE pets SET status = :s, adopted_at = {adopted_at} WHERE id = :id"),
        {"s": status, "id": pet_id},
    )


@contextmanager
def recorded_selects(db: Session) -> Iterator[list[str]]:
    statements: list[str] = []

    def record(conn, cursor, statement, *args) -> None:
        if statement.lstrip().upper().startswith("SELECT"):
            statements.append(" ".join(statement.split()))

    event.listen(db.get_bind(), "before_cursor_execute", record)
    try:
        yield statements
    finally:
        event.remove(db.get_bind(), "before_cursor_execute", record)


def test_add_stores_one_row_with_a_timestamp(db, repo, adopter, new_pet):
    pet_id = new_pet()

    repo.add(adopter, pet_id)

    stored = rows(db, adopter)
    assert list(stored) == [pet_id]
    assert stored[pet_id] is not None


def test_adding_twice_keeps_one_row_and_the_original_created_at(
    db, repo, adopter, new_pet
):
    pet_id = new_pet()
    repo.add(adopter, pet_id)
    set_created_at(db, adopter, pet_id, 0)

    repo.add(adopter, pet_id)

    assert rows(db, adopter) == {pet_id: START}


def test_add_does_not_touch_other_users(db, repo, adopter, make_adopter, new_pet):
    other = make_adopter("Other")
    pet_id = new_pet()
    repo.add(other, pet_id)
    set_created_at(db, other, pet_id, 0)

    repo.add(adopter, pet_id)

    assert rows(db, other) == {pet_id: START}
    assert list(rows(db, adopter)) == [pet_id]


def test_remove_deletes_only_that_favourite(db, repo, adopter, make_adopter, new_pet):
    other = make_adopter("Other")
    kept, removed = new_pet(), new_pet()
    repo.add(adopter, kept)
    repo.add(adopter, removed)
    repo.add(other, removed)

    repo.remove(adopter, removed)

    assert list(rows(db, adopter)) == [kept]
    assert list(rows(db, other)) == [removed]


def test_removing_a_missing_favourite_is_a_no_op(db, repo, adopter, new_pet):
    pet_id = new_pet()
    repo.add(adopter, pet_id)

    repo.remove(adopter, new_pet())
    repo.remove(adopter, uuid.uuid4())

    assert list(rows(db, adopter)) == [pet_id]


def test_missing_pet_is_an_integrity_error_not_ignored(db, repo, adopter):
    with pytest.raises(IntegrityError) as raised:
        repo.add(adopter, uuid.uuid4())

    assert "fk_favourites_pet_id_pets" in str(raised.value.orig)
    db.rollback()


def test_list_is_newest_first_with_pet_id_breaking_ties(db, repo, adopter, new_pet):
    oldest, newest = new_pet(), new_pet()
    tied = sorted([new_pet(), new_pet()])
    for pet_id, minutes in [(oldest, 0), (newest, 30), (tied[0], 10), (tied[1], 10)]:
        repo.add(adopter, pet_id)
        set_created_at(db, adopter, pet_id, minutes)

    listed = [pet.id for pet in repo.list_pets(adopter)]

    assert listed == [newest, tied[1], tied[0], oldest]


def test_list_hides_archived_pets_but_keeps_their_rows(db, repo, adopter, new_pet):
    visible = {status: new_pet() for status in ("available", "reserved", "adopted")}
    archived = new_pet()
    for pet_id in [*visible.values(), archived]:
        repo.add(adopter, pet_id)
    for status, pet_id in visible.items():
        if status != "available":
            set_status(db, pet_id, status)
    set_status(db, archived, "archived")
    db.expire_all()

    listed = repo.list_pets(adopter)

    assert {pet.id for pet in listed} == set(visible.values())
    assert {pet.status.value for pet in listed} == set(visible)
    assert archived in rows(db, adopter)


def test_list_only_returns_the_users_favourites(
    db, repo, adopter, make_adopter, new_pet
):
    other = make_adopter("Other")
    mine, theirs = new_pet(), new_pet()
    repo.add(adopter, mine)
    repo.add(other, theirs)

    assert [pet.id for pet in repo.list_pets(adopter)] == [mine]
    assert repo.list_pets(make_adopter("Nobody")) == []


def test_list_loads_photos_and_exposes_the_primary_url(db, repo, adopter, new_pet):
    pet_id = new_pet()
    url = "https://res.cloudinary.com/demo/image/upload/v1/primary.jpg"
    db.execute(
        insert(pet_photos).values(
            pet_id=pet_id,
            url=url,
            cloudinary_public_id=f"pet-adoption/test/pets/{pet_id}/primary",
            is_primary=True,
        )
    )
    repo.add(adopter, pet_id)
    db.expire_all()

    (pet,) = repo.list_pets(adopter)

    assert "photos" not in inspect(pet).unloaded
    assert pet.primary_photo_url == url


def test_list_loads_photos_in_one_query_whatever_the_count(db, repo, adopter, new_pet):
    def favourite_with_photos() -> None:
        pet_id = new_pet()
        for index in range(2):
            db.execute(
                insert(pet_photos).values(
                    pet_id=pet_id,
                    url=f"https://res.cloudinary.com/demo/image/upload/v1/{index}.jpg",
                    cloudinary_public_id=f"pet-adoption/test/pets/{pet_id}/{index}",
                    is_primary=index == 0,
                )
            )
        repo.add(adopter, pet_id)

    def count() -> list[str]:
        db.expire_all()
        with recorded_selects(db) as statements:
            listed = repo.list_pets(adopter)
            urls = [pet.primary_photo_url for pet in listed]
        assert all(urls)
        return statements

    favourite_with_photos()
    one = count()
    for _ in range(4):
        favourite_with_photos()
    five = count()

    assert len(one) == len(five) == 2, five
    assert sum("FROM pet_photos" in s for s in five) == 1
