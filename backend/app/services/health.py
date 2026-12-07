import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.entities.health import HealthCheckup, Vaccination
from app.domain.entities.pet import Pet
from app.domain.exceptions import InvalidHealthRecordError, PetHealthLockedError
from app.exceptions import HealthRecordNotFoundError, PetNotFoundError
from app.repositories import pets as pet_repository
from app.rules import health as health_rules
from app.rules import pets as pet_rules
from app.schemas.health import (
    CheckupCreate,
    CheckupUpdate,
    VaccinationCreate,
    VaccinationUpdate,
)


def _lock_editable_pet(db: Session, shelter_id: uuid.UUID, pet_id: uuid.UUID) -> Pet:
    pet = pet_repository.get_for_shelter(db, shelter_id, pet_id, for_update=True)
    if pet is None:
        raise PetNotFoundError
    if not pet_rules.can_edit(pet.status):
        db.rollback()
        raise PetHealthLockedError
    return pet


def _get_record[HealthRecord: (Vaccination, HealthCheckup)](
    db: Session, model: type[HealthRecord], pet_id: uuid.UUID, record_id: uuid.UUID
) -> HealthRecord:
    record = db.scalar(
        select(model).where(model.id == record_id, model.pet_id == pet_id)
    )
    if record is None:
        db.rollback()
        raise HealthRecordNotFoundError
    return record


def _vaccination_problem(record: Vaccination) -> tuple[str, str] | None:
    return health_rules.vaccination_date_problem(
        record.administered_on, record.next_due_on
    )


def _checkup_problem(record: HealthCheckup) -> tuple[str, str] | None:
    return health_rules.checkup_date_problem(
        record.checkup_date, record.next_checkup_date
    )


def _add[HealthRecord: (Vaccination, HealthCheckup)](
    db: Session, shelter_id: uuid.UUID, pet_id: uuid.UUID, record: HealthRecord
) -> HealthRecord:
    _lock_editable_pet(db, shelter_id, pet_id)
    db.add(record)
    db.commit()
    return record


def _update[HealthRecord: (Vaccination, HealthCheckup)](
    db: Session,
    shelter_id: uuid.UUID,
    pet_id: uuid.UUID,
    model: type[HealthRecord],
    record_id: uuid.UUID,
    changes: dict,
    find_problem,
) -> HealthRecord:
    pet = _lock_editable_pet(db, shelter_id, pet_id)
    record = _get_record(db, model, pet.id, record_id)
    for field, value in changes.items():
        setattr(record, field, value)
    problem = find_problem(record)
    if problem is not None:
        db.rollback()
        raise InvalidHealthRecordError(*problem)
    db.commit()
    return record


def _delete[HealthRecord: (Vaccination, HealthCheckup)](
    db: Session,
    shelter_id: uuid.UUID,
    pet_id: uuid.UUID,
    model: type[HealthRecord],
    record_id: uuid.UUID,
) -> None:
    pet = _lock_editable_pet(db, shelter_id, pet_id)
    db.delete(_get_record(db, model, pet.id, record_id))
    db.commit()


def add_vaccination(
    db: Session, shelter_id: uuid.UUID, pet_id: uuid.UUID, data: VaccinationCreate
) -> Vaccination:
    return _add(db, shelter_id, pet_id, Vaccination(pet_id=pet_id, **data.model_dump()))


def update_vaccination(
    db: Session,
    shelter_id: uuid.UUID,
    pet_id: uuid.UUID,
    vaccination_id: uuid.UUID,
    data: VaccinationUpdate,
) -> Vaccination:
    return _update(
        db,
        shelter_id,
        pet_id,
        Vaccination,
        vaccination_id,
        data.model_dump(exclude_unset=True),
        _vaccination_problem,
    )


def delete_vaccination(
    db: Session, shelter_id: uuid.UUID, pet_id: uuid.UUID, vaccination_id: uuid.UUID
) -> None:
    _delete(db, shelter_id, pet_id, Vaccination, vaccination_id)


def add_checkup(
    db: Session, shelter_id: uuid.UUID, pet_id: uuid.UUID, data: CheckupCreate
) -> HealthCheckup:
    return _add(
        db, shelter_id, pet_id, HealthCheckup(pet_id=pet_id, **data.model_dump())
    )


def update_checkup(
    db: Session,
    shelter_id: uuid.UUID,
    pet_id: uuid.UUID,
    checkup_id: uuid.UUID,
    data: CheckupUpdate,
) -> HealthCheckup:
    return _update(
        db,
        shelter_id,
        pet_id,
        HealthCheckup,
        checkup_id,
        data.model_dump(exclude_unset=True),
        _checkup_problem,
    )


def delete_checkup(
    db: Session, shelter_id: uuid.UUID, pet_id: uuid.UUID, checkup_id: uuid.UUID
) -> None:
    _delete(db, shelter_id, pet_id, HealthCheckup, checkup_id)
