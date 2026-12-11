import uuid
from datetime import UTC, date, datetime

import pytest
from sqlalchemy import event, insert, inspect
from sqlalchemy.orm import Session

from app.api.dependencies import get_health_record_service as health_service
from app.api.dependencies import get_pet_service as pet_service
from app.application import exceptions as errors
from app.application.schemas.health import (
    CheckupCreate,
    CheckupUpdate,
    VaccinationCreate,
    VaccinationUpdate,
)
from app.application.schemas.pet import PetCreate, PetDetail
from app.domain import exceptions as domain_errors
from app.domain.entities.health import HealthCheckup, Vaccination
from app.domain.enums.pets import PetStatus
from app.infrastructure.persistence.tables import pet_photos


@pytest.fixture
def shelter(make_shelter) -> uuid.UUID:
    return make_shelter("Shelter A")


@pytest.fixture
def other_shelter(make_shelter) -> uuid.UUID:
    return make_shelter("Shelter B")


@pytest.fixture
def pet(db: Session, shelter: uuid.UUID):
    return pet_service(db).create(
        shelter,
        PetCreate(name="Bella", species="dog", sex="female", size="medium"),
    )


def vaccinate(db, shelter, pet, **fields) -> Vaccination:
    data = {"vaccine_name": "Rabies", "administered_on": date(2026, 6, 1), **fields}
    return health_service(db).add_vaccination(
        shelter, pet.id, VaccinationCreate(**data)
    )


def check_up(db, shelter, pet, **fields) -> HealthCheckup:
    data = {"checkup_date": date(2026, 6, 1), **fields}
    return health_service(db).add_checkup(shelter, pet.id, CheckupCreate(**data))


def lock(db: Session, pet, status: PetStatus) -> None:
    pet.status = status
    if status == PetStatus.ADOPTED:
        pet.adopted_at = datetime.now(UTC)
    db.commit()


def test_add_records_and_read_them_in_pet_detail(db, shelter, pet):
    vaccinate(db, shelter, pet, administered_on=date(2026, 1, 1))
    vaccinate(db, shelter, pet, vaccine_name="DHPP", administered_on=date(2026, 5, 1))
    check_up(
        db,
        shelter,
        pet,
        checkup_date=date(2026, 2, 1),
        next_checkup_date=date(2026, 8, 1),
    )
    check_up(
        db,
        shelter,
        pet,
        checkup_date=date(2026, 7, 1),
        next_checkup_date=date(2027, 1, 1),
    )
    db.expire_all()

    detail = PetDetail.model_validate(pet_service(db).get_public(pet.id))
    assert [v.vaccine_name for v in detail.vaccinations] == ["DHPP", "Rabies"]
    assert [c.checkup_date for c in detail.health_checkups] == [
        date(2026, 7, 1),
        date(2026, 2, 1),
    ]
    assert detail.last_checkup_date == date(2026, 7, 1)
    assert detail.next_checkup_date == date(2027, 1, 1)


@pytest.mark.parametrize("owner", [False, True], ids=["public", "shelter"])
def test_pet_detail_loads_photos_and_health_in_four_queries(db, shelter, pet, owner):
    vaccinate(db, shelter, pet)
    check_up(db, shelter, pet)
    db.execute(
        insert(pet_photos).values(
            pet_id=pet.id,
            url="https://res.cloudinary.com/demo/image/upload/v1/a.jpg",
            cloudinary_public_id=f"pet-adoption/test/pets/{pet.id}/a",
            is_primary=True,
        )
    )
    pet_id = pet.id
    db.expire_all()
    service = pet_service(db)
    statements = []
    listener = lambda *args: statements.append(args[2].split()[0])
    event.listen(db.get_bind(), "before_cursor_execute", listener)
    try:
        if owner:
            loaded = service.get_for_shelter(shelter, pet_id, with_health=True)
        else:
            loaded = service.get_public(pet_id)
        loaded_selects = statements.count("SELECT")
        unloaded = inspect(loaded).unloaded
        detail = PetDetail.model_validate(loaded)
    finally:
        event.remove(db.get_bind(), "before_cursor_execute", listener)

    assert not {"photos", "vaccinations", "health_checkups"} & unloaded
    assert loaded_selects == statements.count("SELECT") == 4, statements
    assert len(detail.vaccinations) == 1 and len(detail.health_checkups) == 1
    assert [photo.is_primary for photo in detail.photos] == [True]
    assert (
        detail.primary_photo_url
        == "https://res.cloudinary.com/demo/image/upload/v1/a.jpg"
    )


def test_other_shelter_cannot_touch_health_records(db, shelter, other_shelter, pet):
    record = vaccinate(db, shelter, pet)
    with pytest.raises(errors.PetNotFoundError):
        vaccinate(db, other_shelter, pet)
    with pytest.raises(errors.PetNotFoundError):
        health_service(db).update_vaccination(
            other_shelter, pet.id, record.id, VaccinationUpdate(vaccine_name="X")
        )
    with pytest.raises(errors.PetNotFoundError):
        health_service(db).delete_vaccination(other_shelter, pet.id, record.id)
    db.refresh(record)
    assert record.vaccine_name == "Rabies"


def test_record_must_belong_to_the_pet_in_the_url(db, shelter, pet):
    other_pet = pet_service(db).create(
        shelter, PetCreate(name="Max", species="cat", sex="male", size="small")
    )
    record = check_up(db, shelter, other_pet)
    with pytest.raises(errors.HealthRecordNotFoundError):
        health_service(db).update_checkup(
            shelter, pet.id, record.id, CheckupUpdate(vet_name="X")
        )
    with pytest.raises(errors.HealthRecordNotFoundError):
        health_service(db).delete_checkup(shelter, pet.id, record.id)
    with pytest.raises(errors.HealthRecordNotFoundError):
        health_service(db).delete_checkup(shelter, pet.id, uuid.uuid4())


@pytest.mark.parametrize("status", [PetStatus.ADOPTED, PetStatus.ARCHIVED])
def test_health_records_of_locked_pets_are_read_only(db, shelter, pet, status):
    vaccination = vaccinate(db, shelter, pet)
    checkup = check_up(db, shelter, pet)
    lock(db, pet, status)
    with pytest.raises(domain_errors.PetHealthLockedError):
        vaccinate(db, shelter, pet)
    with pytest.raises(domain_errors.PetHealthLockedError):
        health_service(db).update_vaccination(
            shelter, pet.id, vaccination.id, VaccinationUpdate(vaccine_name="X")
        )
    with pytest.raises(domain_errors.PetHealthLockedError):
        health_service(db).delete_checkup(shelter, pet.id, checkup.id)


def test_reserved_pet_health_records_stay_editable(db, shelter, pet):
    lock(db, pet, PetStatus.RESERVED)
    record = vaccinate(db, shelter, pet)
    updated = health_service(db).update_vaccination(
        shelter, pet.id, record.id, VaccinationUpdate(administered_by="Dr Lee")
    )
    assert updated.administered_by == "Dr Lee"


@pytest.mark.parametrize(
    ("stored", "change"),
    [
        ({"administered_on": date(2026, 6, 1)}, {"next_due_on": date(2026, 5, 1)}),
        (
            {"administered_on": date(2026, 1, 1), "next_due_on": date(2026, 3, 1)},
            {"administered_on": date(2026, 4, 1)},
        ),
    ],
    ids=[
        "new next_due before stored administered",
        "new administered after stored next_due",
    ],
)
def test_vaccination_partial_update_validates_combined_dates(
    db, shelter, pet, stored, change
):
    record = vaccinate(db, shelter, pet, **stored)
    with pytest.raises(domain_errors.InvalidHealthRecordError):
        health_service(db).update_vaccination(
            shelter, pet.id, record.id, VaccinationUpdate(**change)
        )
    db.refresh(record)
    assert (record.administered_on, record.next_due_on) == (
        stored["administered_on"],
        stored.get("next_due_on"),
    )


@pytest.mark.parametrize(
    ("stored", "change"),
    [
        ({"checkup_date": date(2026, 6, 1)}, {"next_checkup_date": date(2026, 5, 1)}),
        (
            {"checkup_date": date(2026, 1, 1), "next_checkup_date": date(2026, 3, 1)},
            {"checkup_date": date(2026, 4, 1)},
        ),
    ],
    ids=[
        "new next_checkup before stored checkup",
        "new checkup after stored next_checkup",
    ],
)
def test_checkup_partial_update_validates_combined_dates(
    db, shelter, pet, stored, change
):
    record = check_up(db, shelter, pet, **stored)
    with pytest.raises(domain_errors.InvalidHealthRecordError):
        health_service(db).update_checkup(
            shelter, pet.id, record.id, CheckupUpdate(**change)
        )
    db.refresh(record)
    assert (record.checkup_date, record.next_checkup_date) == (
        stored["checkup_date"],
        stored.get("next_checkup_date"),
    )


def test_valid_partial_updates_are_saved(db, shelter, pet):
    vaccination = vaccinate(
        db, shelter, pet, administered_on=date(2026, 1, 1), next_due_on=date(2026, 3, 1)
    )
    moved = health_service(db).update_vaccination(
        shelter,
        pet.id,
        vaccination.id,
        VaccinationUpdate(next_due_on=date(2027, 1, 1)),
    )
    assert moved.next_due_on == date(2027, 1, 1)
    cleared = health_service(db).update_vaccination(
        shelter, pet.id, vaccination.id, VaccinationUpdate(next_due_on=None)
    )
    assert cleared.next_due_on is None and cleared.vaccine_name == "Rabies"
    checkup = check_up(db, shelter, pet, checkup_date=date(2026, 2, 1))
    updated = health_service(db).update_checkup(
        shelter, pet.id, checkup.id, CheckupUpdate(weight_kg="12.30")
    )
    assert str(updated.weight_kg) == "12.30" and updated.checkup_date == date(
        2026, 2, 1
    )


def test_delete_removes_record(db, shelter, pet):
    record = check_up(db, shelter, pet)
    health_service(db).delete_checkup(shelter, pet.id, record.id)
    assert db.get(HealthCheckup, record.id) is None
