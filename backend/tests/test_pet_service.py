import itertools
import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_pet_service as pet_service
from app.application import exceptions as errors
from app.application.schemas.pet import (
    PetCreate,
    PetListParams,
    PetUpdate,
    ShelterPetListParams,
)
from app.domain import exceptions as domain_errors
from app.domain.entities.pet import Pet
from app.domain.enums.pets import PetStatus


def add_pet(db: Session, shelter_id: uuid.UUID, **overrides) -> Pet:
    data = {"name": "Pet", "species": "dog", "sex": "female", "size": "medium"}
    data.update({k: v for k, v in overrides.items() if k in PetCreate.model_fields})
    pet = pet_service(db).create(shelter_id, PetCreate(**data))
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


def all_public(db: Session, page_size: int = 50, **params) -> list[Pet]:
    pets: list[Pet] = []
    while True:
        page, total = pet_service(db).list_public(
            PetListParams(limit=page_size, offset=len(pets), **params)
        )
        pets.extend(page)
        if not page or len(pets) >= total:
            break
    assert len(pets) == len({pet.id for pet in pets}) == total
    return pets


def own_names(pets: list[Pet], shelter_id: uuid.UUID) -> list[str]:
    return [pet.name for pet in pets if pet.shelter_id == shelter_id]


def available_ids_oracle(db: Session) -> list[uuid.UUID]:
    return list(
        db.scalars(
            text(
                "SELECT id FROM pets WHERE status = 'available' "
                "ORDER BY created_at DESC, id DESC"
            )
        )
    )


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

    listed = {
        status: all_public(db, **params)
        for status, params in [
            (PetStatus.AVAILABLE, {}),
            (PetStatus.RESERVED, {"status": "reserved"}),
            (PetStatus.ADOPTED, {"status": "adopted"}),
        ]
    }
    assert own_names(listed[PetStatus.AVAILABLE], shelter) == ["Available"]
    assert own_names(listed[PetStatus.RESERVED], shelter) == ["Reserved"]
    assert own_names(listed[PetStatus.ADOPTED], shelter) == ["Adopted"]
    for status, pets in listed.items():
        assert all(pet.status == status for pet in pets)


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

    cases = [
        ({"species": "dog"}, {"Puppy", "Old dog", "Unknown age"}),
        ({"size": "small"}, {"Puppy", "Cat"}),
        ({"sex": "female", "species": "dog"}, {"Old dog"}),
        ({"min_age_months": 12}, {"Old dog", "Cat"}),
        ({"max_age_months": 24}, {"Puppy", "Cat"}),
        ({"min_age_months": 12, "max_age_months": 48}, {"Cat"}),
    ]
    for params, expected in cases:
        pets = all_public(db, **params)
        assert set(own_names(pets, shelter)) == expected, params
        for pet in pets:
            assert pet.status == PetStatus.AVAILABLE
            for field in ("species", "size", "sex"):
                if field in params:
                    assert getattr(pet, field) == params[field]
            if "min_age_months" in params:
                assert pet.age_months is not None
                assert pet.age_months >= params["min_age_months"]
            if "max_age_months" in params:
                assert pet.age_months is not None
                assert pet.age_months <= params["max_age_months"]


def test_public_list_paginates_newest_first(db: Session, shelter: uuid.UUID):
    before = available_ids_oracle(db)
    created = {add_pet(db, shelter, name=f"Pet {index}").id for index in range(5)}
    expected = available_ids_oracle(db)
    assert len(expected) == len(before) + 5 and created <= set(expected)

    page, total = pet_service(db).list_public(PetListParams(limit=2, offset=2))
    assert total == len(expected)
    assert [p.id for p in page] == expected[2:4]
    walked = all_public(db, page_size=2)
    assert [p.id for p in walked] == expected
    assert all(a.created_at >= b.created_at for a, b in itertools.pairwise(walked))


def test_public_detail_hides_archived(db: Session, shelter: uuid.UUID):
    visible = add_pet(db, shelter, name="Visible")
    archived = add_pet(db, shelter, name="Gone", status=PetStatus.ARCHIVED)
    assert pet_service(db).get_public(visible.id).id == visible.id
    with pytest.raises(errors.PetNotFoundError):
        pet_service(db).get_public(archived.id)
    with pytest.raises(errors.PetNotFoundError):
        pet_service(db).get_public(uuid.uuid4())


def test_shelter_list_includes_archived_and_only_own_pets(
    db: Session, shelter: uuid.UUID, other_shelter: uuid.UUID
):
    add_pet(db, shelter, name="Mine")
    add_pet(db, shelter, name="Mine archived", status=PetStatus.ARCHIVED)
    add_pet(db, other_shelter, name="Theirs")

    items, total = pet_service(db).list_for_shelter(shelter, ShelterPetListParams())
    assert {p.name for p in items} == {"Mine", "Mine archived"} and total == 2
    archived, _ = pet_service(db).list_for_shelter(
        shelter, ShelterPetListParams(status="archived")
    )
    assert [p.name for p in archived] == ["Mine archived"]
    own_archived = pet_service(db).get_for_shelter(shelter, archived[0].id)
    assert own_archived.status == PetStatus.ARCHIVED


def test_other_shelters_pets_look_like_they_do_not_exist(
    db: Session, shelter: uuid.UUID, other_shelter: uuid.UUID
):
    theirs = add_pet(db, other_shelter, name="Theirs")
    with pytest.raises(errors.PetNotFoundError):
        pet_service(db).get_for_shelter(shelter, theirs.id)
    with pytest.raises(errors.PetNotFoundError):
        pet_service(db).update(shelter, theirs.id, PetUpdate(name="Stolen"))
    with pytest.raises(errors.PetNotFoundError):
        pet_service(db).archive(shelter, theirs.id)
    db.refresh(theirs)
    assert (theirs.name, theirs.status) == ("Theirs", PetStatus.AVAILABLE)


def test_update_changes_only_sent_fields(db: Session, shelter: uuid.UUID):
    pet = add_pet(db, shelter, name="Bella", age_months=12, temperament="Shy")
    before = pet.updated_at
    updated = pet_service(db).update(
        shelter, pet.id, PetUpdate(temperament="Calm", age_months=None)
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
    with pytest.raises(domain_errors.PetNotEditableError):
        pet_service(db).update(shelter, pet.id, PetUpdate(name="Changed"))


def test_reserved_pet_can_still_be_edited(db: Session, shelter: uuid.UUID):
    pet = add_pet(db, shelter, name="Reserved", status=PetStatus.RESERVED)
    assert (
        pet_service(db).update(shelter, pet.id, PetUpdate(name="Renamed")).name
        == "Renamed"
    )


def test_archive_only_available_pets(db: Session, shelter: uuid.UUID):
    pet = add_pet(db, shelter, name="Archive me")
    assert pet_service(db).archive(shelter, pet.id).status == PetStatus.ARCHIVED
    with pytest.raises(domain_errors.PetNotArchivableError):
        pet_service(db).archive(shelter, pet.id)
    reserved = add_pet(db, shelter, name="Reserved", status=PetStatus.RESERVED)
    with pytest.raises(domain_errors.PetNotArchivableError):
        pet_service(db).archive(shelter, reserved.id)


def test_failed_commit_rolls_back_and_leaves_the_session_usable(
    db: Session, shelter: uuid.UUID
):
    pet = add_pet(db, shelter, name="Bella", age_months=12)
    invalid = PetUpdate.model_construct(age_months=-1)

    with pytest.raises(IntegrityError, match="ck_pets_age_months_non_negative"):
        pet_service(db).update(shelter, pet.id, invalid)

    reloaded = pet_service(db).get_for_shelter(shelter, pet.id)
    assert reloaded.age_months == 12
