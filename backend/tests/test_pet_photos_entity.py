import copy
import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.domain.entities.pet import MAX_PHOTOS, Pet
from app.domain.entities.photo import PetPhoto
from app.domain.enums.pets import PetSex, PetSize, PetStatus, Species
from app.domain.exceptions import PetPhotosLockedError, PhotoLimitReachedError

EDITABLE = [PetStatus.AVAILABLE, PetStatus.RESERVED]
LOCKED = [PetStatus.ADOPTED, PetStatus.ARCHIVED]
START = datetime(2026, 12, 1, tzinfo=UTC)


def make_pet(status: PetStatus = PetStatus.AVAILABLE) -> Pet:
    pet = Pet(
        shelter_id=uuid.uuid4(),
        name="Biscuit",
        species=Species.DOG,
        sex=PetSex.MALE,
        size=PetSize.MEDIUM,
        status=status,
    )
    pet.id = uuid.uuid4()
    return pet


def new_photo(pet: Pet, **overrides) -> PetPhoto:
    fields = {
        "pet_id": pet.id,
        "url": "https://res.cloudinary.com/demo/image/upload/v1/photo.jpg",
        "cloudinary_public_id": f"pet-adoption/test/pets/{pet.id}/{uuid.uuid4().hex}",
    }
    return PetPhoto(**(fields | overrides))


def stored_photo(
    pet: Pet,
    minutes: int,
    photo_id: uuid.UUID | None = None,
    is_primary: bool = False,
) -> PetPhoto:
    photo = new_photo(pet, is_primary=is_primary)
    photo.id = photo_id or uuid.uuid4()
    photo.created_at = START + timedelta(minutes=minutes)
    pet.photos.append(photo)
    return photo


def primaries(pet: Pet) -> list[PetPhoto]:
    return [photo for photo in pet.photos if photo.is_primary]


def test_new_photo_is_not_primary_and_has_no_database_fields():
    pet = make_pet()
    photo = new_photo(pet)

    assert photo.is_primary is False
    assert "id" not in vars(photo)
    assert "created_at" not in vars(photo)
    assert pet.photos == []
    assert pet.primary_photo is None


def test_photos_compare_by_identity_not_by_field_values():
    pet = make_pet()

    assert new_photo(pet, cloudinary_public_id="same") != new_photo(
        pet, cloudinary_public_id="same"
    )


@pytest.mark.parametrize("status", EDITABLE)
def test_first_photo_becomes_primary(status):
    pet = make_pet(status)
    photo = new_photo(pet)

    pet.add_photo(photo)

    assert pet.photos == [photo]
    assert pet.primary_photo is photo


def test_later_photos_are_not_primary_even_if_requested():
    pet = make_pet()
    first = stored_photo(pet, 0, is_primary=True)
    second = new_photo(pet, is_primary=True)

    pet.add_photo(second)

    assert second.is_primary is False
    assert primaries(pet) == [first]


def test_photo_added_to_a_pet_without_primary_becomes_primary():
    pet = make_pet()
    existing = stored_photo(pet, 0)
    added = new_photo(pet)

    pet.add_photo(added)

    assert existing.is_primary is False
    assert primaries(pet) == [added]


def test_tenth_photo_is_accepted_and_eleventh_is_refused():
    pet = make_pet()
    for minute in range(MAX_PHOTOS - 1):
        stored_photo(pet, minute, is_primary=minute == 0)

    pet.add_photo(new_photo(pet))
    assert len(pet.photos) == MAX_PHOTOS == 10

    with pytest.raises(PhotoLimitReachedError) as raised:
        pet.add_photo(new_photo(pet))
    assert raised.value.message == "A pet can have at most 10 photos"
    assert len(pet.photos) == MAX_PHOTOS
    assert len(primaries(pet)) == 1


def test_photo_of_another_pet_is_refused():
    pet = make_pet()

    with pytest.raises(ValueError):
        pet.add_photo(new_photo(make_pet()))

    assert pet.photos == []


def test_same_photo_cannot_be_added_twice():
    pet = make_pet()
    photo = new_photo(pet)
    pet.add_photo(photo)

    with pytest.raises(ValueError):
        pet.add_photo(photo)

    assert pet.photos == [photo]


def test_removing_a_photo_keeps_the_primary():
    pet = make_pet()
    primary = stored_photo(pet, 0, is_primary=True)
    other = stored_photo(pet, 1)

    pet.remove_photo(other)

    assert pet.photos == [primary]
    assert pet.primary_photo is primary


def test_removing_the_primary_leaves_promotion_as_a_separate_step():
    pet = make_pet()
    primary = stored_photo(pet, 0, is_primary=True)
    later = stored_photo(pet, 5)
    earliest = stored_photo(pet, 2)

    pet.remove_photo(primary)
    assert primaries(pet) == []

    assert pet.promote_earliest_photo() is earliest
    assert primaries(pet) == [earliest]
    assert later.is_primary is False


def test_removing_the_last_photo_leaves_no_primary_to_promote():
    pet = make_pet()
    only = stored_photo(pet, 0, is_primary=True)

    pet.remove_photo(only)

    assert pet.promote_earliest_photo() is None
    assert pet.photos == []


def test_removing_a_photo_that_is_not_attached_is_refused():
    pet = make_pet()
    stored_photo(pet, 0, is_primary=True)
    detached = new_photo(pet)

    with pytest.raises(ValueError):
        pet.remove_photo(detached)

    assert len(pet.photos) == 1


def test_earliest_promotion_breaks_created_at_ties_by_id():
    pet = make_pet()
    high = stored_photo(pet, 0, photo_id=uuid.UUID(int=2))
    low = stored_photo(pet, 0, photo_id=uuid.UUID(int=1))
    stored_photo(pet, 1, photo_id=uuid.UUID(int=0))

    assert pet.promote_earliest_photo() is low
    assert high.is_primary is False


def test_earliest_promotion_prefers_created_at_over_id():
    pet = make_pet()
    stored_photo(pet, 1, photo_id=uuid.UUID(int=1))
    earlier = stored_photo(pet, 0, photo_id=uuid.UUID(int=9))

    assert pet.promote_earliest_photo() is earlier


def test_earliest_promotion_does_nothing_while_a_primary_exists():
    pet = make_pet()
    stored_photo(pet, 0)
    primary = stored_photo(pet, 1, is_primary=True)

    assert pet.promote_earliest_photo() is None
    assert primaries(pet) == [primary]


def test_primary_change_is_demotion_then_promotion():
    pet = make_pet()
    old = stored_photo(pet, 0, is_primary=True)
    new = stored_photo(pet, 1)

    assert pet.demote_primary_photo() is old
    assert primaries(pet) == []

    pet.promote_photo(new)
    assert primaries(pet) == [new]
    assert old.is_primary is False


def test_promotion_without_demotion_is_refused():
    pet = make_pet()
    old = stored_photo(pet, 0, is_primary=True)
    new = stored_photo(pet, 1)

    with pytest.raises(ValueError):
        pet.promote_photo(new)

    assert primaries(pet) == [old]


def test_promoting_the_current_primary_is_harmless():
    pet = make_pet()
    primary = stored_photo(pet, 0, is_primary=True)

    pet.promote_photo(primary)

    assert primaries(pet) == [primary]


def test_promoting_a_detached_photo_is_refused():
    pet = make_pet()
    detached = new_photo(pet)

    with pytest.raises(ValueError):
        pet.promote_photo(detached)

    assert detached.is_primary is False


def test_demoting_without_a_primary_returns_none():
    pet = make_pet()
    stored_photo(pet, 0)

    assert pet.demote_primary_photo() is None


def test_find_photo_matches_by_id():
    pet = make_pet()
    photo = stored_photo(pet, 0, is_primary=True)

    assert pet.find_photo(photo.id) is photo
    assert pet.find_photo(uuid.uuid4()) is None


@pytest.mark.parametrize("status", LOCKED)
def test_photos_of_adopted_or_archived_pets_cannot_change(status):
    pet = make_pet(status)
    primary = stored_photo(pet, 0, is_primary=True)
    other = stored_photo(pet, 1)
    operations = [
        lambda: pet.add_photo(new_photo(pet)),
        lambda: pet.remove_photo(other),
        lambda: pet.demote_primary_photo(),
        lambda: pet.promote_photo(primary),
        lambda: pet.promote_earliest_photo(),
    ]

    for operation in operations:
        with pytest.raises(PetPhotosLockedError) as raised:
            operation()
        assert raised.value.message == (
            "Photos of adopted or archived pets cannot be changed"
        )

    assert pet.photos == [primary, other]
    assert primaries(pet) == [primary]


@pytest.mark.parametrize("status", LOCKED)
def test_locked_check_comes_before_the_photo_limit(status):
    pet = make_pet(status)
    for minute in range(MAX_PHOTOS):
        stored_photo(pet, minute, is_primary=minute == 0)

    with pytest.raises(PetPhotosLockedError):
        pet.add_photo(new_photo(pet))


def test_every_completed_operation_leaves_exactly_one_primary():
    pet = make_pet()
    for _ in range(3):
        pet.add_photo(new_photo(pet))
    for minute, photo in enumerate(pet.photos):
        photo.id = uuid.uuid4()
        photo.created_at = START + timedelta(minutes=minute)
    assert len(primaries(pet)) == 1

    pet.demote_primary_photo()
    pet.promote_photo(pet.photos[2])
    assert primaries(pet) == [pet.photos[2]]

    pet.remove_photo(pet.photos[2])
    pet.promote_earliest_photo()
    assert primaries(pet) == [pet.photos[0]]


def test_identical_detached_copy_is_not_treated_as_attached():
    pet = make_pet()
    attached = stored_photo(pet, 0, is_primary=True)
    twin = copy.copy(attached)

    for operation in (pet.remove_photo, pet.promote_photo):
        with pytest.raises(ValueError):
            operation(twin)

    assert pet.photos == [attached]
    assert attached.is_primary is True


def test_photo_with_a_persisted_id_cannot_be_added_again():
    pet = make_pet()
    attached = stored_photo(pet, 0, is_primary=True)

    with pytest.raises(ValueError):
        pet.add_photo(copy.copy(attached))

    assert pet.photos == [attached]
