import logging
import re
import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.application.exceptions import (
    PetNotFoundError,
    PhotoNotFoundError,
    PhotoStorageError,
    PhotoStorageNotConfiguredError,
    PhotoTooLargeError,
    UnsupportedPhotoTypeError,
)
from app.application.ports import StoredPhoto
from app.application.services.photos import MAX_PHOTO_BYTES, PhotoService
from app.domain.entities.pet import MAX_PHOTOS, Pet
from app.domain.entities.photo import PetPhoto
from app.domain.enums.pets import PetSex, PetSize, PetStatus, Species
from app.domain.exceptions import PetPhotosLockedError, PhotoLimitReachedError

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 16
START = datetime(2026, 12, 1, tzinfo=UTC)
SHELTER = uuid.uuid4()
OTHER_SHELTER = uuid.uuid4()


def make_pet(status: PetStatus = PetStatus.AVAILABLE, photos: int = 0) -> Pet:
    pet = Pet(
        shelter_id=SHELTER,
        name="Biscuit",
        species=Species.DOG,
        sex=PetSex.MALE,
        size=PetSize.MEDIUM,
        status=status,
    )
    pet.id = uuid.uuid4()
    for minute in range(photos):
        stored_photo(pet, minute, is_primary=minute == 0)
    return pet


def stored_photo(pet: Pet, minutes: int, is_primary: bool = False) -> PetPhoto:
    photo = PetPhoto(
        pet_id=pet.id,
        url=f"https://res.cloudinary.com/demo/image/upload/v1/{minutes}.jpg",
        cloudinary_public_id=f"pet-adoption/test/pets/{pet.id}/{uuid.uuid4().hex}",
        is_primary=is_primary,
    )
    photo.id = uuid.uuid4()
    photo.created_at = START + timedelta(minutes=minutes)
    pet.photos.append(photo)
    return photo


class FakePets:
    def __init__(self, events: list, pet: Pet | None, locked: Pet | None = None):
        self.events = events
        self.pet = pet
        self.locked = locked if locked is not None else pet
        self.current: Pet | None = None

    def get_for_shelter(self, shelter_id, pet_id, *, lock=False, with_health=False):
        self.events.append("lock" if lock else "read")
        pet = self.locked if lock else self.pet
        if pet is None or shelter_id != pet.shelter_id or pet_id != pet.id:
            return None
        self.current = pet
        return pet


class FakePhotos:
    def __init__(self, events: list, pets: FakePets, error: Exception | None = None):
        self.events = events
        self.pets = pets
        self.error = error
        self.snapshots: list[list[tuple[uuid.UUID, bool]]] = []

    def flush(self) -> None:
        self.events.append("flush")
        if self.error is not None:
            raise self.error
        pet = self.pets.current
        assert pet is not None
        self.snapshots.append([(photo.id, photo.is_primary) for photo in pet.photos])


class FakeStorage:
    def __init__(self, events: list) -> None:
        self.events = events
        self.uploads: list[tuple[bytes, str]] = []
        self.deleted: list[str] = []
        self.upload_error: Exception | None = None
        self.delete_error: Exception | None = None
        self.url: str | None = None
        self.public_id: str | None = None

    def upload(self, content: bytes, key: str) -> StoredPhoto:
        self.events.append("upload")
        self.uploads.append((content, key))
        if self.upload_error is not None:
            raise self.upload_error
        public_id = self.public_id or f"pet-adoption/test/{key}"
        url = self.url or f"https://res.cloudinary.com/demo/image/upload/v1/{key}.jpg"
        return StoredPhoto(url=url, public_id=public_id)

    def delete(self, public_id: str) -> None:
        self.events.append("storage-delete")
        self.deleted.append(public_id)
        if self.delete_error is not None:
            raise self.delete_error


class FakeUnitOfWork:
    def __init__(self, events: list, error: Exception | None = None) -> None:
        self.events = events
        self.error = error
        self.rollback_error_after_commit: Exception | None = None

    def commit(self) -> None:
        self.events.append("commit")
        if self.error is not None:
            raise self.error

    def rollback(self) -> None:
        self.events.append("rollback")
        if self.rollback_error_after_commit is not None and "commit" in self.events:
            raise self.rollback_error_after_commit


class Setup:
    def __init__(
        self,
        pet: Pet | None,
        locked: Pet | None = None,
        commit_error: Exception | None = None,
        flush_error: Exception | None = None,
    ) -> None:
        self.events: list[str] = []
        self.pets = FakePets(self.events, pet, locked)
        self.photos = FakePhotos(self.events, self.pets, flush_error)
        self.storage = FakeStorage(self.events)
        self.uow = FakeUnitOfWork(self.events, commit_error)
        self.service = PhotoService(self.pets, self.photos, self.storage, self.uow)


def primaries(pet: Pet) -> list[PetPhoto]:
    return [photo for photo in pet.photos if photo.is_primary]


# Upload


def test_upload_checks_then_uploads_without_a_lock_then_locks_and_commits():
    pet = make_pet()
    setup = Setup(pet)

    photo = setup.service.upload(SHELTER, pet.id, JPEG)

    assert setup.events == ["read", "rollback", "upload", "lock", "commit"]
    ((content, key),) = setup.storage.uploads
    assert content == JPEG
    assert re.fullmatch(rf"pets/{pet.id}/[0-9a-f]{{32}}", key)
    assert pet.photos == [photo]
    assert photo.is_primary is True
    assert photo.pet_id == pet.id
    assert photo.cloudinary_public_id == f"pet-adoption/test/{key}"
    assert photo.url.startswith("https://")


def test_later_upload_is_not_primary():
    pet = make_pet(photos=2)
    setup = Setup(pet)

    photo = setup.service.upload(SHELTER, pet.id, JPEG)

    assert photo.is_primary is False
    assert len(primaries(pet)) == 1


def test_each_upload_gets_a_new_storage_key():
    pet = make_pet()
    setup = Setup(pet)

    setup.service.upload(SHELTER, pet.id, JPEG)
    setup.service.upload(SHELTER, pet.id, JPEG)

    first, second = (key for _, key in setup.storage.uploads)
    assert first != second


@pytest.mark.parametrize(
    ("shelter_id", "pet_exists"),
    [(OTHER_SHELTER, True), (SHELTER, False)],
)
def test_foreign_or_missing_pet_is_not_found_before_anything_else(
    shelter_id, pet_exists
):
    pet = make_pet(photos=MAX_PHOTOS)
    setup = Setup(pet if pet_exists else None)
    setup.service.storage = _unconfigured(setup)

    with pytest.raises(PetNotFoundError):
        setup.service.upload(shelter_id, pet.id, b"not an image")

    assert setup.events == ["read", "rollback"]


@pytest.mark.parametrize("status", [PetStatus.ADOPTED, PetStatus.ARCHIVED])
def test_locked_pet_is_refused_before_the_file_is_checked(status):
    pet = make_pet(status)
    setup = Setup(pet)

    with pytest.raises(PetPhotosLockedError):
        setup.service.upload(SHELTER, pet.id, b"not an image")

    assert setup.storage.uploads == []


@pytest.mark.parametrize(
    ("content", "error"),
    [
        (JPEG + b"\x00" * MAX_PHOTO_BYTES, PhotoTooLargeError),
        (b"plain text named photo.jpg", UnsupportedPhotoTypeError),
    ],
)
def test_invalid_files_never_reach_storage(content, error):
    pet = make_pet()
    setup = Setup(pet)

    with pytest.raises(error):
        setup.service.upload(SHELTER, pet.id, content)

    assert setup.events == ["read", "rollback"]
    assert pet.photos == []


def test_pet_with_ten_photos_is_refused_before_upload():
    pet = make_pet(photos=MAX_PHOTOS)
    setup = Setup(pet)

    with pytest.raises(PhotoLimitReachedError):
        setup.service.upload(SHELTER, pet.id, JPEG)

    assert setup.events == ["read", "rollback"]


def test_invalid_file_is_reported_before_the_photo_limit():
    pet = make_pet(photos=MAX_PHOTOS)
    setup = Setup(pet)

    with pytest.raises(UnsupportedPhotoTypeError):
        setup.service.upload(SHELTER, pet.id, b"text")


def _unconfigured(setup: Setup):
    class Unconfigured(FakeStorage):
        def upload(self, content, key):
            self.events.append("upload")
            raise PhotoStorageNotConfiguredError

        def delete(self, public_id):
            self.events.append("storage-delete")
            raise PhotoStorageNotConfiguredError

    return Unconfigured(setup.events)


def test_missing_storage_configuration_fails_after_all_checks():
    pet = make_pet()
    setup = Setup(pet)
    setup.service.storage = _unconfigured(setup)

    with pytest.raises(PhotoStorageNotConfiguredError):
        setup.service.upload(SHELTER, pet.id, JPEG)

    assert setup.events == ["read", "rollback", "upload"]
    assert pet.photos == []


def test_storage_upload_failure_persists_nothing():
    pet = make_pet()
    setup = Setup(pet)
    setup.storage.upload_error = PhotoStorageError()

    with pytest.raises(PhotoStorageError):
        setup.service.upload(SHELTER, pet.id, JPEG)

    assert setup.events == ["read", "rollback", "upload"]
    assert setup.storage.deleted == []
    assert pet.photos == []


@pytest.mark.parametrize(
    ("url", "public_id"),
    [
        ("http://res.cloudinary.com/demo/image/upload/v1/a.jpg", None),
        ("https://res.cloudinary.com/" + "a" * 474, None),
        (None, "pet-adoption/test/" + "a" * 238),
    ],
)
def test_unusable_storage_result_is_discarded(url, public_id):
    pet = make_pet()
    setup = Setup(pet)
    setup.storage.url = url
    setup.storage.public_id = public_id

    with pytest.raises(PhotoStorageError):
        setup.service.upload(SHELTER, pet.id, JPEG)

    assert setup.events == ["read", "rollback", "upload", "rollback", "storage-delete"]
    assert pet.photos == []


def test_longest_storable_result_is_accepted():
    pet = make_pet()
    setup = Setup(pet)
    setup.storage.url = "https://res.cloudinary.com/" + "a" * 473
    setup.storage.public_id = "pet-adoption/test/" + "a" * 237

    photo = setup.service.upload(SHELTER, pet.id, JPEG)

    assert len(photo.url) == 500
    assert len(photo.cloudinary_public_id) == 255


def test_database_failure_after_upload_deletes_the_uploaded_photo():
    pet = make_pet()
    failure = RuntimeError("database down")
    setup = Setup(pet, commit_error=failure)

    with pytest.raises(RuntimeError) as raised:
        setup.service.upload(SHELTER, pet.id, JPEG)

    assert raised.value is failure
    assert setup.events == [
        "read",
        "rollback",
        "upload",
        "lock",
        "commit",
        "rollback",
        "storage-delete",
    ]
    ((_, key),) = setup.storage.uploads
    assert setup.storage.deleted == [f"pet-adoption/test/{key}"]


@pytest.mark.parametrize(
    "delete_error",
    [PhotoStorageError(), PhotoStorageNotConfiguredError(), RuntimeError("bug")],
)
def test_failed_compensation_is_logged_and_the_original_error_wins(
    caplog, delete_error
):
    pet = make_pet()
    failure = RuntimeError("database down")
    setup = Setup(pet, commit_error=failure)
    setup.storage.delete_error = delete_error

    with caplog.at_level(logging.WARNING), pytest.raises(RuntimeError) as raised:
        setup.service.upload(SHELTER, pet.id, JPEG)

    assert raised.value is failure
    (public_id,) = setup.storage.deleted
    (record,) = caplog.records
    assert record.levelno == logging.WARNING
    assert public_id in record.getMessage()
    assert str(pet.id) in record.getMessage()


def test_failed_rollback_still_deletes_the_uploaded_photo():
    pet = make_pet()
    commit_failure = RuntimeError("database down")
    rollback_failure = RuntimeError("connection lost")
    setup = Setup(pet, commit_error=commit_failure)
    setup.uow.rollback_error_after_commit = rollback_failure

    with pytest.raises(RuntimeError) as raised:
        setup.service.upload(SHELTER, pet.id, JPEG)

    assert raised.value is rollback_failure
    assert raised.value.__context__ is commit_failure
    assert setup.events[-3:] == ["commit", "rollback", "storage-delete"]
    ((_, key),) = setup.storage.uploads
    assert setup.storage.deleted == [f"pet-adoption/test/{key}"]


def test_photo_limit_reached_while_uploading_is_compensated():
    precheck = make_pet(photos=MAX_PHOTOS - 1)
    locked = make_pet(photos=MAX_PHOTOS)
    locked.id = precheck.id
    setup = Setup(precheck, locked=locked)

    with pytest.raises(PhotoLimitReachedError):
        setup.service.upload(SHELTER, precheck.id, JPEG)

    assert setup.events[-3:] == ["lock", "rollback", "storage-delete"]
    assert len(setup.storage.deleted) == 1
    assert len(locked.photos) == MAX_PHOTOS


@pytest.mark.parametrize(
    ("locked_status", "error"),
    [(PetStatus.ADOPTED, PetPhotosLockedError), (None, PetNotFoundError)],
)
def test_pet_changed_while_uploading_is_compensated(locked_status, error):
    precheck = make_pet()
    locked = None
    if locked_status is not None:
        locked = make_pet(locked_status)
        locked.id = precheck.id
    setup = Setup(precheck)
    setup.pets.locked = locked

    with pytest.raises(error):
        setup.service.upload(SHELTER, precheck.id, JPEG)

    assert setup.events[-3:] == ["lock", "rollback", "storage-delete"]
    assert len(setup.storage.deleted) == 1


# Set primary


def test_set_primary_demotes_flushes_then_promotes_and_commits():
    pet = make_pet(photos=3)
    old, _, target = pet.photos
    setup = Setup(pet)

    result = setup.service.set_primary(SHELTER, pet.id, target.id)

    assert result is target
    assert setup.events == ["lock", "flush", "commit"]
    (snapshot,) = setup.photos.snapshots
    assert not any(is_primary for _, is_primary in snapshot)
    assert primaries(pet) == [target]
    assert old.is_primary is False


def test_setting_the_current_primary_writes_nothing():
    pet = make_pet(photos=2)
    primary = pet.photos[0]
    setup = Setup(pet)

    assert setup.service.set_primary(SHELTER, pet.id, primary.id) is primary

    assert setup.events == ["lock", "commit"]
    assert primaries(pet) == [primary]


def test_set_primary_never_needs_storage():
    pet = make_pet(photos=2)
    setup = Setup(pet)
    setup.service.storage = _unconfigured(setup)

    setup.service.set_primary(SHELTER, pet.id, pet.photos[1].id)

    assert "upload" not in setup.events and "storage-delete" not in setup.events


def test_photo_of_another_pet_is_not_found_for_set_primary():
    pet = make_pet(photos=2)
    other = make_pet(photos=1)
    setup = Setup(pet)

    with pytest.raises(PhotoNotFoundError):
        setup.service.set_primary(SHELTER, pet.id, other.photos[0].id)

    assert setup.events == ["lock", "rollback"]
    assert primaries(pet) == [pet.photos[0]]


def test_set_primary_on_a_foreign_pet_is_not_found():
    pet = make_pet(photos=2)
    setup = Setup(pet)

    with pytest.raises(PetNotFoundError):
        setup.service.set_primary(OTHER_SHELTER, pet.id, pet.photos[1].id)

    assert setup.events == ["lock", "rollback"]


@pytest.mark.parametrize("status", [PetStatus.ADOPTED, PetStatus.ARCHIVED])
def test_locked_pet_is_refused_before_the_photo_is_looked_up(status):
    pet = make_pet(status, photos=1)
    setup = Setup(pet)

    with pytest.raises(PetPhotosLockedError):
        setup.service.set_primary(SHELTER, pet.id, uuid.uuid4())
    with pytest.raises(PetPhotosLockedError):
        setup.service.delete(SHELTER, pet.id, uuid.uuid4())


def test_set_primary_flush_failure_rolls_back():
    pet = make_pet(photos=2)
    failure = RuntimeError("index violated")
    setup = Setup(pet, flush_error=failure)

    with pytest.raises(RuntimeError) as raised:
        setup.service.set_primary(SHELTER, pet.id, pet.photos[1].id)

    assert raised.value is failure
    assert setup.events == ["lock", "flush", "rollback"]


# Delete


def test_deleting_the_primary_flushes_before_promoting_then_deletes_from_storage():
    pet = make_pet(photos=3)
    primary, earliest, _ = pet.photos
    setup = Setup(pet)

    setup.service.delete(SHELTER, pet.id, primary.id)

    assert setup.events == ["lock", "flush", "commit", "storage-delete"]
    (snapshot,) = setup.photos.snapshots
    assert primary.id not in [photo_id for photo_id, _ in snapshot]
    assert not any(is_primary for _, is_primary in snapshot)
    assert primaries(pet) == [earliest]
    assert setup.storage.deleted == [primary.cloudinary_public_id]


def test_deleting_a_non_primary_photo_keeps_the_primary():
    pet = make_pet(photos=3)
    primary, _, other = pet.photos
    setup = Setup(pet)

    setup.service.delete(SHELTER, pet.id, other.id)

    assert setup.events == ["lock", "flush", "commit", "storage-delete"]
    (snapshot,) = setup.photos.snapshots
    assert (primary.id, True) in snapshot
    assert primaries(pet) == [primary]
    assert setup.storage.deleted == [other.cloudinary_public_id]


def test_deleting_the_last_photo_leaves_no_primary():
    pet = make_pet(photos=1)
    setup = Setup(pet)

    setup.service.delete(SHELTER, pet.id, pet.photos[0].id)

    assert pet.photos == []


@pytest.mark.parametrize(
    "delete_error",
    [PhotoStorageError(), PhotoStorageNotConfiguredError(), RuntimeError("bug")],
)
def test_storage_deletion_failure_after_commit_is_logged_not_raised(
    caplog, delete_error
):
    pet = make_pet(photos=2)
    primary, photo = pet.photos
    setup = Setup(pet)
    setup.storage.delete_error = delete_error

    with caplog.at_level(logging.WARNING):
        assert setup.service.delete(SHELTER, pet.id, photo.id) is None

    assert setup.events == ["lock", "flush", "commit", "storage-delete"]
    assert [p.id for p in pet.photos] == [primary.id]
    assert primary.is_primary is True
    (record,) = caplog.records
    assert record.levelno == logging.WARNING
    assert photo.cloudinary_public_id in record.getMessage()


def test_database_failure_on_delete_rolls_back_and_keeps_the_stored_photo():
    pet = make_pet(photos=2)
    failure = RuntimeError("database down")
    setup = Setup(pet, commit_error=failure)

    with pytest.raises(RuntimeError) as raised:
        setup.service.delete(SHELTER, pet.id, pet.photos[0].id)

    assert raised.value is failure
    assert setup.events == ["lock", "flush", "commit", "rollback"]
    assert setup.storage.deleted == []


def test_photo_of_another_pet_is_not_found_for_delete():
    pet = make_pet(photos=1)
    other = make_pet(photos=1)
    setup = Setup(pet)

    with pytest.raises(PhotoNotFoundError):
        setup.service.delete(SHELTER, pet.id, other.photos[0].id)

    assert setup.events == ["lock", "rollback"]
    assert len(pet.photos) == 1
    assert setup.storage.deleted == []


def test_delete_on_a_foreign_pet_is_not_found():
    pet = make_pet(photos=1)
    setup = Setup(pet)

    with pytest.raises(PetNotFoundError):
        setup.service.delete(OTHER_SHELTER, pet.id, pet.photos[0].id)

    assert setup.storage.deleted == []
