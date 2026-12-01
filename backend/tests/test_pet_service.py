import itertools
import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy.orm import Session

from app.models import Pet
from app.models.pet import PetStatus
from app.schemas.pet import PetCreate, PetListParams, PetUpdate, ShelterPetListParams
from app.services import pets as service


def add_pet(db: Session, shelter_id: uuid.UUID, **overrides) -> Pet:
    data = {"name": "Pet", "species": "dog", "sex": "female", "size": "medium"}
    data.update({k: v for k, v in overrides.items() if k in PetCreate.model_fields})
    pet = service.create_pet(db, shelter_id, PetCreate(**data))
    status = overrides.get("status")
    if status is not None:
        pet.status = status
        if status == PetStatus.ADOPTED:
            pet.adopted_at = datetime.now(UTC)
        db.commit()
    return pet


@pytest.fixture
def shelter(make_shelter) -> uuid.UUID:
    return make_shelter("Shelter A")


@pytest.fixture
def other_shelter(make_shelter) -> uuid.UUID:
    return make_shelter("Shelter B")


def public_names(db: Session, **params) -> list[str]:
    items, _ = service.list_public_pets(db, PetListParams(**params))
    return [pet.name for pet in items]


def test_create_sets_owner_and_defaults(db: Session, shelter: uuid.UUID):
    pet = add_pet(db, shelter, name="Bella")
    assert pet.shelter_id == shelter
    assert pet.status == PetStatus.AVAILABLE
    assert pet.created_at is not None and pet.updated_at is not None


def test_public_list_defaults_to_available_and_never_shows_archived(
    db: Session, shelter: uuid.UUID
):
    add_pet(db, shelter, name="Available")
    add_pet(db, shelter, name="Reserved", status=PetStatus.RESERVED)
    add_pet(db, shelter, name="Adopted", status=PetStatus.ADOPTED)
    add_pet(db, shelter, name="Archived", status=PetStatus.ARCHIVED)

    assert public_names(db) == ["Available"]
    assert public_names(db, status="reserved") == ["Reserved"]
    assert public_names(db, status="adopted") == ["Adopted"]
    assert "Archived" not in public_names(db) + public_names(db, status="reserved")


def test_public_list_filters(db: Session, shelter: uuid.UUID):
    add_pet(
        db, shelter, name="Puppy", species="dog", size="small", sex="male", age_months=4
    )
    add_pet(
        db,
        shelter,
        name="Old dog",
        species="dog",
        size="large",
        sex="female",
        age_months=96,
    )
    add_pet(
        db,
        shelter,
        name="Cat",
        species="cat",
        size="small",
        sex="female",
        age_months=24,
    )
    add_pet(db, shelter, name="Unknown age", species="dog", size="medium", sex="male")

    assert set(public_names(db, species="dog")) == {"Puppy", "Old dog", "Unknown age"}
    assert set(public_names(db, size="small")) == {"Puppy", "Cat"}
    assert set(public_names(db, sex="female", species="dog")) == {"Old dog"}
    assert set(public_names(db, min_age_months=12)) == {"Old dog", "Cat"}
    assert set(public_names(db, max_age_months=24)) == {"Puppy", "Cat"}
    assert set(public_names(db, min_age_months=12, max_age_months=48)) == {"Cat"}


def test_public_list_paginates_newest_first(db: Session, shelter: uuid.UUID):
    for index in range(5):
        add_pet(db, shelter, name=f"Pet {index}")
    page, total = service.list_public_pets(db, PetListParams(limit=2, offset=2))
    assert total == 5
    assert len(page) == 2
    all_pets, _ = service.list_public_pets(db, PetListParams())
    assert [p.id for p in page] == [p.id for p in all_pets[2:4]]
    assert all(a.created_at >= b.created_at for a, b in itertools.pairwise(all_pets))


def test_public_detail_hides_archived(db: Session, shelter: uuid.UUID):
    visible = add_pet(db, shelter, name="Visible")
    archived = add_pet(db, shelter, name="Gone", status=PetStatus.ARCHIVED)
    assert service.get_public_pet(db, visible.id).id == visible.id
    with pytest.raises(service.PetNotFoundError):
        service.get_public_pet(db, archived.id)
    with pytest.raises(service.PetNotFoundError):
        service.get_public_pet(db, uuid.uuid4())


def test_shelter_list_includes_archived_and_only_own_pets(
    db: Session, shelter: uuid.UUID, other_shelter: uuid.UUID
):
    add_pet(db, shelter, name="Mine")
    add_pet(db, shelter, name="Mine archived", status=PetStatus.ARCHIVED)
    add_pet(db, other_shelter, name="Theirs")

    items, total = service.list_shelter_pets(db, shelter, ShelterPetListParams())
    assert {p.name for p in items} == {"Mine", "Mine archived"} and total == 2
    archived, _ = service.list_shelter_pets(
        db, shelter, ShelterPetListParams(status="archived")
    )
    assert [p.name for p in archived] == ["Mine archived"]
    own_archived = service.get_shelter_pet(db, shelter, archived[0].id)
    assert own_archived.status == PetStatus.ARCHIVED


def test_other_shelters_pets_look_like_they_do_not_exist(
    db: Session, shelter: uuid.UUID, other_shelter: uuid.UUID
):
    theirs = add_pet(db, other_shelter, name="Theirs")
    with pytest.raises(service.PetNotFoundError):
        service.get_shelter_pet(db, shelter, theirs.id)
    with pytest.raises(service.PetNotFoundError):
        service.update_pet(db, shelter, theirs.id, PetUpdate(name="Stolen"))
    with pytest.raises(service.PetNotFoundError):
        service.archive_pet(db, shelter, theirs.id)
    db.refresh(theirs)
    assert (theirs.name, theirs.status) == ("Theirs", PetStatus.AVAILABLE)


def test_update_changes_only_sent_fields(db: Session, shelter: uuid.UUID):
    pet = add_pet(db, shelter, name="Bella", age_months=12, temperament="Shy")
    before = pet.updated_at
    updated = service.update_pet(
        db, shelter, pet.id, PetUpdate(temperament="Calm", age_months=None)
    )
    assert (updated.name, updated.temperament, updated.age_months) == (
        "Bella",
        "Calm",
        None,
    )
    assert updated.updated_at >= before


@pytest.mark.parametrize("status", [PetStatus.ADOPTED, PetStatus.ARCHIVED])
def test_adopted_and_archived_pets_are_read_only(
    db: Session, shelter: uuid.UUID, status: PetStatus
):
    pet = add_pet(db, shelter, name="Locked", status=status)
    with pytest.raises(service.PetNotEditableError):
        service.update_pet(db, shelter, pet.id, PetUpdate(name="Changed"))


def test_reserved_pet_can_still_be_edited(db: Session, shelter: uuid.UUID):
    pet = add_pet(db, shelter, name="Reserved", status=PetStatus.RESERVED)
    assert (
        service.update_pet(db, shelter, pet.id, PetUpdate(name="Renamed")).name
        == "Renamed"
    )


def test_archive_only_available_pets(db: Session, shelter: uuid.UUID):
    pet = add_pet(db, shelter, name="Archive me")
    assert service.archive_pet(db, shelter, pet.id).status == PetStatus.ARCHIVED
    with pytest.raises(service.PetNotArchivableError):
        service.archive_pet(db, shelter, pet.id)
    reserved = add_pet(db, shelter, name="Reserved", status=PetStatus.RESERVED)
    with pytest.raises(service.PetNotArchivableError):
        service.archive_pet(db, shelter, reserved.id)
