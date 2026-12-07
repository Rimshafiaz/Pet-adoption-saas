import uuid

import pytest

from app.domain.entities.pet import Pet
from app.domain.enums.pets import PetSex, PetSize, PetStatus, SpayNeuterStatus, Species
from app.domain.exceptions import (
    PetHealthLockedError,
    PetNotArchivableError,
    PetNotEditableError,
)

EDITABLE = [PetStatus.AVAILABLE, PetStatus.RESERVED]
LOCKED = [PetStatus.ADOPTED, PetStatus.ARCHIVED]


def make_pet(**overrides) -> Pet:
    fields = {
        "shelter_id": uuid.uuid4(),
        "name": "Biscuit",
        "species": Species.DOG,
        "sex": PetSex.MALE,
        "size": PetSize.MEDIUM,
        "breed": "Beagle",
        "description": "Friendly",
    }
    return Pet(**(fields | overrides))


def test_new_pet_uses_business_defaults_without_an_id():
    pet = make_pet()

    assert pet.status == PetStatus.AVAILABLE
    assert pet.spay_neuter_status == SpayNeuterStatus.UNKNOWN
    assert pet.adopter_id is None
    assert pet.adopted_at is None
    assert "Biscuit" in repr(pet)


def test_pets_compare_by_identity_not_by_field_values():
    shelter_id = uuid.uuid4()

    assert make_pet(shelter_id=shelter_id) != make_pet(shelter_id=shelter_id)


@pytest.mark.parametrize("status", EDITABLE)
def test_update_applies_only_given_fields_including_explicit_none(status):
    pet = make_pet(status=status)

    pet.update_details({"name": "Biscuit II", "breed": None})

    assert pet.name == "Biscuit II"
    assert pet.breed is None
    assert pet.description == "Friendly"
    assert pet.status == status


@pytest.mark.parametrize("status", LOCKED)
def test_update_is_rejected_unless_editable_and_leaves_pet_unchanged(status):
    pet = make_pet(status=status)

    with pytest.raises(PetNotEditableError):
        pet.update_details({"name": "Changed"})

    assert pet.name == "Biscuit"


@pytest.mark.parametrize(
    "field", ["status", "adopter_id", "adopted_at", "shelter_id", "id"]
)
def test_update_rejects_fields_outside_the_allowlist(field):
    pet = make_pet()

    with pytest.raises(ValueError, match=field):
        pet.update_details({"name": "Changed", field: None})

    assert pet.name == "Biscuit"
    assert pet.status == PetStatus.AVAILABLE


def test_archive_moves_an_available_pet_to_archived():
    pet = make_pet()

    pet.archive()

    assert pet.status == PetStatus.ARCHIVED


@pytest.mark.parametrize(
    "status", [PetStatus.RESERVED, PetStatus.ADOPTED, PetStatus.ARCHIVED]
)
def test_archive_is_rejected_unless_available(status):
    pet = make_pet(status=status)

    with pytest.raises(PetNotArchivableError):
        pet.archive()

    assert pet.status == status


@pytest.mark.parametrize("status", EDITABLE)
def test_health_records_are_editable_while_pet_is_editable(status):
    make_pet(status=status).ensure_health_records_editable()


@pytest.mark.parametrize("status", LOCKED)
def test_health_records_are_locked_once_adopted_or_archived(status):
    with pytest.raises(PetHealthLockedError):
        make_pet(status=status).ensure_health_records_editable()
