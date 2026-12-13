import tempfile
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import event, insert, text
from sqlalchemy.orm import Session

from app.api.dependencies import get_photo_storage
from app.application.exceptions import PhotoStorageError
from app.application.ports import StoredPhoto
from app.application.services.photos import MAX_PHOTO_BYTES
from app.domain.entities.pet import MAX_PHOTOS
from app.infrastructure.persistence.tables import pet_photos
from app.infrastructure.photo_storage import UnconfiguredPhotoStorage
from app.main import app

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 16
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16
PHOTO_FIELDS = {"id", "url", "is_primary", "created_at"}
NEW_PET = {"name": "Bella", "species": "dog", "sex": "female", "size": "medium"}
START = datetime(2026, 12, 1, tzinfo=UTC)
PET_NOT_FOUND = {"detail": "Pet not found"}
PHOTO_NOT_FOUND = {"detail": "Photo not found"}


class FakeStorage:
    def __init__(self) -> None:
        self.uploads: list[tuple[int, str]] = []
        self.deleted: list[str] = []
        self.upload_error: Exception | None = None

    def upload(self, content: bytes, key: str) -> StoredPhoto:
        self.uploads.append((len(content), key))
        if self.upload_error is not None:
            raise self.upload_error
        return StoredPhoto(
            url=f"https://res.cloudinary.com/demo/image/upload/v1/{key}.jpg",
            public_id=f"pet-adoption/test/{key}",
        )

    def delete(self, public_id: str) -> None:
        self.deleted.append(public_id)


@pytest.fixture(autouse=True)
def storage(api) -> FakeStorage:
    fake = FakeStorage()
    app.dependency_overrides[get_photo_storage] = lambda: fake
    return fake


@pytest.fixture
def shelter(make_shelter) -> uuid.UUID:
    return make_shelter("Shelter A")


@pytest.fixture
def pet_id(api, shelter) -> str:
    return create_pet(api, shelter)


def create_pet(api, shelter_id: uuid.UUID) -> str:
    api.login(shelter_id)
    response = api.post("/pets", json=NEW_PET)
    assert response.status_code == 201, response.text
    assert response.json()["primary_photo_url"] is None
    return response.json()["id"]


def upload(
    api,
    pet_id: str,
    content: bytes = JPEG,
    filename: str = "photo.jpg",
    content_type: str = "image/jpeg",
):
    return api.post(
        f"/pets/{pet_id}/photos", files={"file": (filename, content, content_type)}
    )


def insert_photo(
    db: Session, pet_id: str, minutes: int, *, is_primary: bool = False
) -> str:
    photo_id = uuid.uuid4()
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
    return str(photo_id)


def photo_url(photo_id: str) -> str:
    return f"https://res.cloudinary.com/demo/image/upload/v1/{photo_id}.jpg"


def all_public_pets(api) -> list[dict]:
    items: list[dict] = []
    while True:
        body = api.get("/pets", params={"limit": 50, "offset": len(items)}).json()
        items.extend(body["items"])
        if not body["items"] or len(items) >= body["total"]:
            return items


def detail_photos(api, pet_id: str) -> list[dict]:
    response = api.get(f"/shelter/pets/{pet_id}")
    assert response.status_code == 200, response.text
    return response.json()["photos"]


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


# Upload


def test_upload_returns_only_public_photo_fields(api, pet_id, storage):
    response = upload(api, pet_id)

    assert response.status_code == 201, response.text
    body = response.json()
    assert set(body) == PHOTO_FIELDS
    assert body["is_primary"] is True
    assert "cloudinary_public_id" not in response.text
    ((size, key),) = storage.uploads
    assert size == len(JPEG)
    assert key.startswith(f"pets/{pet_id}/")


def test_filename_and_content_type_cannot_make_text_an_image(api, pet_id, storage):
    response = upload(
        api, pet_id, b"just text saved as photo.jpg", "photo.jpg", "image/jpeg"
    )

    assert response.status_code == 415
    assert response.json() == {"detail": "Photos must be JPEG, PNG or WebP images"}
    assert storage.uploads == []


@pytest.mark.parametrize(
    ("content", "filename", "content_type"),
    [(PNG, "notes.txt", "text/plain"), (JPEG, "photo.png", "image/png")],
)
def test_real_image_is_accepted_whatever_it_is_called(
    api, pet_id, content, filename, content_type
):
    response = upload(api, pet_id, content, filename, content_type)

    assert response.status_code == 201, response.text


@pytest.fixture
def reads(monkeypatch) -> list[tuple[tuple, int]]:
    calls: list[tuple[tuple, int]] = []
    original = tempfile.SpooledTemporaryFile.read

    def spy(self, *args):
        result = original(self, *args)
        calls.append((args, len(result)))
        return result

    monkeypatch.setattr(tempfile.SpooledTemporaryFile, "read", spy)
    return calls


def test_upload_reads_at_most_one_byte_beyond_the_limit(api, pet_id, storage, reads):
    oversized = JPEG + b"\x00" * (MAX_PHOTO_BYTES + 4096)

    response = upload(api, pet_id, oversized)

    assert response.status_code == 413
    assert response.json() == {"detail": "Photos must be 5 MB or smaller"}
    assert reads == [((MAX_PHOTO_BYTES + 1,), MAX_PHOTO_BYTES + 1)]
    assert storage.uploads == []


def test_one_byte_over_the_limit_is_too_large(api, pet_id, storage):
    content = JPEG + b"\x00" * (MAX_PHOTO_BYTES + 1 - len(JPEG))

    assert upload(api, pet_id, content).status_code == 413
    assert storage.uploads == []


def test_exactly_the_limit_is_uploaded_in_full(api, pet_id, storage, reads):
    content = JPEG + b"\x00" * (MAX_PHOTO_BYTES - len(JPEG))

    response = upload(api, pet_id, content)

    assert response.status_code == 201, response.text
    assert reads == [((MAX_PHOTO_BYTES + 1,), MAX_PHOTO_BYTES)]
    assert storage.uploads[0][0] == MAX_PHOTO_BYTES


def test_missing_file_is_a_validation_error(api, pet_id):
    response = api.post(f"/pets/{pet_id}/photos")

    assert response.status_code == 422


def test_photo_limit_is_a_conflict(api, db, pet_id, storage):
    for minute in range(MAX_PHOTOS):
        insert_photo(db, pet_id, minute, is_primary=minute == 0)

    response = upload(api, pet_id)

    assert response.status_code == 409
    assert response.json() == {"detail": "A pet can have at most 10 photos"}
    assert storage.uploads == []


def test_archived_pet_photos_cannot_change(api, db, pet_id, storage):
    photo = insert_photo(db, pet_id, 0, is_primary=True)
    assert api.post(f"/pets/{pet_id}/archive").status_code == 200
    locked = {"detail": "Photos of adopted or archived pets cannot be changed"}

    for response in (
        upload(api, pet_id),
        api.delete(f"/pets/{pet_id}/photos/{photo}"),
        api.post(f"/pets/{pet_id}/photos/{photo}/primary"),
    ):
        assert (response.status_code, response.json()) == (409, locked)
    assert storage.uploads == [] and storage.deleted == []
    assert [p["id"] for p in detail_photos(api, pet_id)] == [photo]


def test_missing_storage_configuration_is_service_unavailable(api, db, pet_id):
    app.dependency_overrides[get_photo_storage] = UnconfiguredPhotoStorage

    response = upload(api, pet_id)

    assert response.status_code == 503
    assert response.json() == {"detail": "Photo storage is not configured"}
    assert detail_photos(api, pet_id) == []


def test_storage_failure_is_a_bad_gateway_without_upstream_details(
    api, pet_id, storage
):
    failure = PhotoStorageError()
    failure.__cause__ = RuntimeError("upstream said: invalid signature for key")
    storage.upload_error = failure

    response = upload(api, pet_id)

    assert response.status_code == 502
    assert response.json() == {"detail": "Photo storage failed"}
    assert detail_photos(api, pet_id) == []


# Authentication and ownership


def test_photo_endpoints_require_a_logged_in_shelter(
    api, db, pet_id, make_adopter, storage
):
    photo = insert_photo(db, pet_id, 0, is_primary=True)
    requests = [
        lambda: upload(api, pet_id),
        lambda: api.delete(f"/pets/{pet_id}/photos/{photo}"),
        lambda: api.post(f"/pets/{pet_id}/photos/{photo}/primary"),
    ]

    api.login(None)
    assert [request().status_code for request in requests] == [401, 401, 401]
    api.login(make_adopter())
    assert [request().json() for request in requests] == [
        {"detail": "Insufficient permissions"}
    ] * 3
    assert storage.uploads == [] and storage.deleted == []


def test_another_shelters_pet_is_not_found(
    api, db, shelter, pet_id, make_shelter, storage
):
    photo = insert_photo(db, pet_id, 0, is_primary=True)
    app.dependency_overrides[get_photo_storage] = UnconfiguredPhotoStorage
    api.login(make_shelter("Shelter B"))

    for response in (
        upload(api, pet_id, b"not an image"),
        api.delete(f"/pets/{pet_id}/photos/{photo}"),
        api.post(f"/pets/{pet_id}/photos/{photo}/primary"),
    ):
        assert (response.status_code, response.json()) == (404, PET_NOT_FOUND)

    app.dependency_overrides[get_photo_storage] = lambda: storage
    for response in (
        upload(api, pet_id, JPEG),
        api.delete(f"/pets/{pet_id}/photos/{photo}"),
        api.post(f"/pets/{pet_id}/photos/{photo}/primary"),
    ):
        assert (response.status_code, response.json()) == (404, PET_NOT_FOUND)
    assert (storage.uploads, storage.deleted) == ([], [])

    api.login(shelter)
    assert [(p["id"], p["is_primary"]) for p in detail_photos(api, pet_id)] == [
        (photo, True)
    ]


def test_unknown_or_foreign_photo_is_not_found(api, db, shelter, pet_id, storage):
    other_pet = create_pet(api, shelter)
    foreign = insert_photo(db, other_pet, 0, is_primary=True)
    insert_photo(db, pet_id, 0, is_primary=True)

    for photo in (foreign, str(uuid.uuid4())):
        for response in (
            api.delete(f"/pets/{pet_id}/photos/{photo}"),
            api.post(f"/pets/{pet_id}/photos/{photo}/primary"),
        ):
            assert (response.status_code, response.json()) == (404, PHOTO_NOT_FOUND)
    assert storage.deleted == []
    assert [p["id"] for p in detail_photos(api, other_pet)] == [foreign]


# Set primary and delete


def test_set_primary_returns_the_new_primary(api, db, pet_id):
    old = insert_photo(db, pet_id, 0, is_primary=True)
    new = insert_photo(db, pet_id, 1)

    response = api.post(f"/pets/{pet_id}/photos/{new}/primary")

    assert response.status_code == 200
    assert set(response.json()) == PHOTO_FIELDS
    assert (response.json()["id"], response.json()["is_primary"]) == (new, True)
    assert [(p["id"], p["is_primary"]) for p in detail_photos(api, pet_id)] == [
        (new, True),
        (old, False),
    ]


def test_deleting_the_primary_promotes_the_earliest(api, db, pet_id, storage):
    primary = insert_photo(db, pet_id, 0, is_primary=True)
    later = insert_photo(db, pet_id, 20)
    earliest = insert_photo(db, pet_id, 10)

    response = api.delete(f"/pets/{pet_id}/photos/{primary}")

    assert response.status_code == 204
    assert response.content == b""
    assert [(p["id"], p["is_primary"]) for p in detail_photos(api, pet_id)] == [
        (earliest, True),
        (later, False),
    ]
    assert storage.deleted == [
        f"pet-adoption/test/pets/{pet_id}/{primary.replace('-', '')}"
    ]


def test_delete_succeeds_without_storage_configuration(api, db, pet_id):
    photo = insert_photo(db, pet_id, 0, is_primary=True)
    app.dependency_overrides[get_photo_storage] = UnconfiguredPhotoStorage

    response = api.delete(f"/pets/{pet_id}/photos/{photo}")

    assert response.status_code == 204
    assert detail_photos(api, pet_id) == []


def test_set_primary_works_without_storage_configuration(api, db, pet_id):
    insert_photo(db, pet_id, 0, is_primary=True)
    other = insert_photo(db, pet_id, 1)
    app.dependency_overrides[get_photo_storage] = UnconfiguredPhotoStorage

    response = api.post(f"/pets/{pet_id}/photos/{other}/primary")

    assert response.status_code == 200


# Pet list and detail


def test_pet_detail_lists_photos_primary_first_then_by_age(api, db, shelter, pet_id):
    first = insert_photo(db, pet_id, 0)
    primary = insert_photo(db, pet_id, 30, is_primary=True)
    second = insert_photo(db, pet_id, 10)
    expected = [primary, first, second]

    api.login(None)
    public = api.get(f"/pets/{pet_id}")
    assert public.status_code == 200
    assert [p["id"] for p in public.json()["photos"]] == expected
    assert all(set(p) == PHOTO_FIELDS for p in public.json()["photos"])
    assert public.json()["primary_photo_url"] == photo_url(primary)
    assert "cloudinary_public_id" not in public.text

    api.login(shelter)
    assert [p["id"] for p in detail_photos(api, pet_id)] == expected


def test_pet_without_photos_has_no_primary_photo(api, pet_id):
    api.login(None)
    body = api.get(f"/pets/{pet_id}").json()

    assert (body["photos"], body["primary_photo_url"]) == ([], None)


def test_pet_lists_show_the_primary_photo_url(api, db, shelter, pet_id, make_adopter):
    insert_photo(db, pet_id, 0)
    primary = insert_photo(db, pet_id, 5, is_primary=True)
    bare = create_pet(api, shelter)
    adopter = make_adopter()

    api.login(shelter)
    own = {p["id"]: p for p in api.get("/shelter/pets").json()["items"]}
    assert own[pet_id]["primary_photo_url"] == photo_url(primary)
    assert own[bare]["primary_photo_url"] is None
    assert "photos" not in own[pet_id]

    api.login(None)
    public = {p["id"]: p for p in all_public_pets(api)}
    assert public[pet_id]["primary_photo_url"] == photo_url(primary)
    assert public[bare]["primary_photo_url"] is None

    db.execute(
        text(
            "UPDATE pets SET status = 'adopted', adopter_id = :a, adopted_at = now() "
            "WHERE id = :id"
        ),
        {"a": adopter, "id": pet_id},
    )
    db.commit()
    api.login(adopter)
    (adopted,) = api.get("/me/adopted-pets").json()
    assert adopted["primary_photo_url"] == photo_url(primary)


def test_write_responses_include_the_primary_photo_url(api, db, shelter, pet_id):
    primary = insert_photo(db, pet_id, 0, is_primary=True)

    updated = api.patch(f"/pets/{pet_id}", json={"name": "Max"})
    archived = api.post(f"/pets/{pet_id}/archive")

    assert updated.json()["primary_photo_url"] == photo_url(primary)
    assert archived.json()["primary_photo_url"] == photo_url(primary)
    assert [p["id"] for p in detail_photos(api, pet_id)] == [primary]


def test_mark_adopted_response_includes_the_primary_photo_url(
    api, db, shelter, pet_id, make_adopter
):
    insert_photo(db, pet_id, 0)
    primary = insert_photo(db, pet_id, 5, is_primary=True)
    api.login(make_adopter())
    application = api.post(
        f"/pets/{pet_id}/applications", json={"housing_type": "house"}
    )
    assert application.status_code == 201, application.text
    api.login(shelter)
    approved = api.post(f"/applications/{application.json()['id']}/approve")
    assert approved.status_code == 200, approved.text

    adopted = api.post(f"/pets/{pet_id}/mark-adopted")

    assert adopted.status_code == 200, adopted.text
    assert adopted.json()["status"] == "adopted"
    assert adopted.json()["primary_photo_url"] == photo_url(primary)


@pytest.mark.parametrize("path", ["/shelter/pets", "/pets", "/me/adopted-pets"])
def test_pet_lists_load_photos_in_one_query_whatever_the_page_size(
    api, db, shelter, make_adopter, path
):
    adopter = make_adopter()

    def add_pet_with_photos() -> None:
        pet = create_pet(api, shelter)
        insert_photo(db, pet, 0, is_primary=True)
        insert_photo(db, pet, 1)
        if path == "/me/adopted-pets":
            db.execute(
                text(
                    "UPDATE pets SET status = 'adopted', adopter_id = :a, "
                    "adopted_at = now() WHERE id = :id"
                ),
                {"a": adopter, "id": pet},
            )
            db.commit()

    def count_queries() -> list[str]:
        api.login(adopter if path == "/me/adopted-pets" else shelter)
        db.expire_all()
        with recorded_statements(db) as statements:
            assert api.get(path).status_code == 200
        return statements

    add_pet_with_photos()
    one = count_queries()
    for _ in range(4):
        add_pet_with_photos()
    five = count_queries()

    assert len(one) == len(five), (one, five)
    assert sum("FROM pet_photos" in s for s in five) == 1, five
