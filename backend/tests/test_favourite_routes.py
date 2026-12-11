import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import event, func, insert, select, text, update
from sqlalchemy.orm import Session

from app.application.schemas.pet import PetRead
from app.infrastructure.persistence.repositories import SqlAlchemyFavouriteRepository
from app.infrastructure.persistence.tables import favourites, pet_photos

NEW_PET = {"name": "Bella", "species": "dog", "sex": "female", "size": "medium"}
START = datetime(2026, 12, 1, tzinfo=UTC)
PET_NOT_FOUND = {"detail": "Pet not found"}
PET_READ_FIELDS = set(PetRead.model_json_schema()["properties"])


@pytest.fixture
def shelter(make_shelter) -> uuid.UUID:
    return make_shelter("Shelter A")


@pytest.fixture
def adopter(make_adopter) -> uuid.UUID:
    return make_adopter()


@pytest.fixture
def new_pet(api, shelter):
    def create() -> str:
        api.login(shelter)
        response = api.post("/pets", json=NEW_PET)
        assert response.status_code == 201, response.text
        return response.json()["id"]

    return create


def favourite(api, adopter, pet_id: str):
    api.login(adopter)
    return api.put(f"/pets/{pet_id}/favourite")


def unfavourite(api, adopter, pet_id: str):
    api.login(adopter)
    return api.delete(f"/pets/{pet_id}/favourite")


def listed(api, adopter) -> list[dict]:
    api.login(adopter)
    response = api.get("/me/favourites")
    assert response.status_code == 200, response.text
    return response.json()


def stored(db: Session, user_id) -> dict[str, datetime]:
    return {
        str(pet_id): created_at
        for pet_id, created_at in db.execute(
            select(favourites.c.pet_id, favourites.c.created_at).where(
                favourites.c.user_id == user_id
            )
        )
    }


def total_rows(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(favourites))


def set_created_at(db: Session, user_id, pet_id: str, minutes: int) -> None:
    db.execute(
        update(favourites)
        .where(favourites.c.user_id == user_id, favourites.c.pet_id == pet_id)
        .values(created_at=START + timedelta(minutes=minutes))
    )
    db.commit()


def set_status(db: Session, pet_id: str, status: str) -> None:
    adopted_at = "now()" if status == "adopted" else "NULL"
    db.execute(
        text(f"UPDATE pets SET status = :s, adopted_at = {adopted_at} WHERE id = :id"),
        {"s": status, "id": pet_id},
    )
    db.commit()


def add_photo(db: Session, pet_id: str, index: int, *, is_primary: bool) -> str:
    url = f"https://res.cloudinary.com/demo/image/upload/v1/{pet_id}-{index}.jpg"
    db.execute(
        insert(pet_photos).values(
            pet_id=pet_id,
            url=url,
            cloudinary_public_id=f"pet-adoption/test/pets/{pet_id}/{index}",
            is_primary=is_primary,
        )
    )
    db.commit()
    return url


@contextmanager
def recorded_statements(db: Session) -> Iterator[list[str]]:
    statements: list[str] = []

    def record(conn, cursor, statement, *args) -> None:
        if not statement.startswith(("SAVEPOINT", "RELEASE", "ROLLBACK")):
            statements.append(" ".join(statement.split()))

    event.listen(db.get_bind(), "before_cursor_execute", record)
    try:
        yield statements
    finally:
        event.remove(db.get_bind(), "before_cursor_execute", record)


# Adding and removing


def test_put_returns_204_and_the_pet_is_listed_as_pet_read(api, db, adopter, new_pet):
    pet_id = new_pet()
    url = add_photo(db, pet_id, 0, is_primary=True)

    response = favourite(api, adopter, pet_id)

    assert response.status_code == 204
    assert response.content == b""
    (item,) = listed(api, adopter)
    assert item["id"] == pet_id
    assert set(item) == PET_READ_FIELDS
    assert item["primary_photo_url"] == url
    assert "photos" not in item
    assert "cloudinary_public_id" not in str(item)


def test_repeated_put_is_idempotent_and_keeps_the_original_created_at(
    api, db, adopter, new_pet
):
    pet_id = new_pet()
    assert favourite(api, adopter, pet_id).status_code == 204
    set_created_at(db, adopter, pet_id, 0)

    second = favourite(api, adopter, pet_id)

    assert second.status_code == 204
    assert stored(db, adopter) == {pet_id: START}


def test_delete_returns_204_and_is_idempotent(api, db, adopter, new_pet):
    kept, removed, never = new_pet(), new_pet(), new_pet()
    favourite(api, adopter, kept)
    favourite(api, adopter, removed)

    first = unfavourite(api, adopter, removed)
    second = unfavourite(api, adopter, removed)
    untouched = unfavourite(api, adopter, never)

    assert [r.status_code for r in (first, second, untouched)] == [204] * 3
    assert first.content == b""
    assert [item["id"] for item in listed(api, adopter)] == [kept]


def test_empty_list(api, adopter):
    assert listed(api, adopter) == []


def test_list_is_newest_first(api, db, adopter, new_pet):
    oldest, newest, middle = new_pet(), new_pet(), new_pet()
    for pet_id, minutes in [(oldest, 0), (newest, 20), (middle, 10)]:
        favourite(api, adopter, pet_id)
        set_created_at(db, adopter, pet_id, minutes)

    assert [item["id"] for item in listed(api, adopter)] == [newest, middle, oldest]


@pytest.mark.parametrize("status", ["reserved", "adopted"])
def test_reserved_and_adopted_pets_can_be_favourited_and_stay_listed(
    api, db, adopter, new_pet, status
):
    before, after = new_pet(), new_pet()
    favourite(api, adopter, before)
    set_status(db, before, status)
    set_status(db, after, status)

    assert favourite(api, adopter, after).status_code == 204
    assert unfavourite(api, adopter, after).status_code == 204
    assert [(i["id"], i["status"]) for i in listed(api, adopter)] == [(before, status)]


# Missing and archived pets


def test_unknown_pet_is_not_found_and_nothing_is_stored(api, db, adopter):
    unknown = str(uuid.uuid4())

    for response in (
        favourite(api, adopter, unknown),
        unfavourite(api, adopter, unknown),
    ):
        assert (response.status_code, response.json()) == (404, PET_NOT_FOUND)
    assert total_rows(db) == 0


def test_malformed_pet_id_is_a_validation_error(api, adopter):
    for response in (
        favourite(api, adopter, "not-a-uuid"),
        unfavourite(api, adopter, "not-a-uuid"),
    ):
        assert response.status_code == 422


def test_archived_pets_are_not_found_and_hidden_but_rows_are_kept(
    api, db, adopter, new_pet
):
    favourited, fresh = new_pet(), new_pet()
    favourite(api, adopter, favourited)
    for pet_id in (favourited, fresh):
        set_status(db, pet_id, "archived")

    for response in (
        favourite(api, adopter, fresh),
        unfavourite(api, adopter, favourited),
        favourite(api, adopter, favourited),
    ):
        assert (response.status_code, response.json()) == (404, PET_NOT_FOUND)
    assert listed(api, adopter) == []
    assert set(stored(db, adopter)) == {favourited}


# Authorisation and isolation


def test_adopters_only_see_and_change_their_own_favourites(
    api, db, adopter, make_adopter, new_pet
):
    other = make_adopter("Other")
    shared, mine = new_pet(), new_pet()
    favourite(api, adopter, shared)
    favourite(api, adopter, mine)
    favourite(api, other, shared)

    assert unfavourite(api, other, shared).status_code == 204
    assert unfavourite(api, other, mine).status_code == 204

    assert {item["id"] for item in listed(api, adopter)} == {shared, mine}
    assert listed(api, other) == []


def test_anonymous_shelter_and_unregistered_users_are_refused(
    api, db, shelter, new_pet
):
    pet_id = new_pet()
    requests = [
        lambda: api.put(f"/pets/{pet_id}/favourite"),
        lambda: api.delete(f"/pets/{pet_id}/favourite"),
        lambda: api.get("/me/favourites"),
    ]

    api.login(None)
    assert [request().status_code for request in requests] == [401] * 3
    api.login(shelter)
    assert [(r.status_code, r.json()) for r in (req() for req in requests)] == [
        (403, {"detail": "Insufficient permissions"})
    ] * 3
    api.login(uuid.uuid4())
    assert [request().json() for request in requests] == [
        {"detail": "Onboarding required"}
    ] * 3
    assert total_rows(db) == 0


# Failures leave nothing behind


def test_failed_add_leaves_no_row(api, db, adopter, new_pet, monkeypatch):
    pet_id = new_pet()
    original = SqlAlchemyFavouriteRepository.add

    def add_then_fail(self, user_id, target):
        original(self, user_id, target)
        raise RuntimeError("failure after insert")

    monkeypatch.setattr(SqlAlchemyFavouriteRepository, "add", add_then_fail)

    with pytest.raises(RuntimeError):
        favourite(api, adopter, pet_id)

    assert stored(db, adopter) == {}


def test_failed_remove_keeps_the_row(api, db, adopter, new_pet, monkeypatch):
    pet_id = new_pet()
    favourite(api, adopter, pet_id)
    original = SqlAlchemyFavouriteRepository.remove

    def remove_then_fail(self, user_id, target):
        original(self, user_id, target)
        raise RuntimeError("failure after delete")

    monkeypatch.setattr(SqlAlchemyFavouriteRepository, "remove", remove_then_fail)

    with pytest.raises(RuntimeError):
        unfavourite(api, adopter, pet_id)

    assert set(stored(db, adopter)) == {pet_id}


# Query count


def test_list_loads_photos_in_one_query_whatever_the_count(api, db, adopter, new_pet):
    def favourite_with_photos() -> None:
        pet_id = new_pet()
        add_photo(db, pet_id, 0, is_primary=True)
        add_photo(db, pet_id, 1, is_primary=False)
        favourite(api, adopter, pet_id)

    def statements() -> list[str]:
        api.login(adopter)
        db.expire_all()
        with recorded_statements(db) as recorded:
            response = api.get("/me/favourites")
        assert response.status_code == 200
        assert all(item["primary_photo_url"] for item in response.json())
        return recorded

    favourite_with_photos()
    one = statements()
    for _ in range(4):
        favourite_with_photos()
    five = statements()

    assert len(one) == len(five), (one, five)
    assert sum("FROM pet_photos" in s for s in five) == 1, five
