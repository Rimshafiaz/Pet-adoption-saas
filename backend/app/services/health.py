import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, FieldValidationError, NotFoundError
from app.models import HealthCheckup, Pet, Vaccination
from app.schemas.health import (
    CheckupCreate,
    CheckupUpdate,
    VaccinationCreate,
    VaccinationUpdate,
)
from app.services.pets import EDITABLE_STATUSES, get_shelter_pet


class HealthRecordNotFoundError(NotFoundError):
    message = "Health record not found"


class PetHealthLockedError(ConflictError):
    message = "Health records of adopted or archived pets cannot be changed"


class InvalidHealthRecordError(FieldValidationError):
    pass


def _lock_editable_pet(db: Session, shelter_id: uuid.UUID, pet_id: uuid.UUID) -> Pet:
    pet = get_shelter_pet(db, shelter_id, pet_id, for_update=True)
    if pet.status not in EDITABLE_STATUSES:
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
    if record.next_due_on is not None and record.next_due_on < record.administered_on:
        return "next_due_on", "next_due_on cannot be before administered_on"
    return None


def _checkup_problem(record: HealthCheckup) -> tuple[str, str] | None:
    if (
        record.next_checkup_date is not None
        and record.next_checkup_date < record.checkup_date
    ):
        return "next_checkup_date", "next_checkup_date cannot be before checkup_date"
    return None


def _add[HealthRecord: (Vaccination, HealthCheckup)](
    db: Session, shelter_id: uuid.UUID, pet_id: uuid.UUID, record: HealthRecord
) -> HealthRecord:
    pet = _lock_editable_pet(db, shelter_id, pet_id)
    record.pet_id = pet.id
    db.add(record)
    db.commit()
    db.refresh(record)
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
    db.refresh(record)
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
    return _add(db, shelter_id, pet_id, Vaccination(**data.model_dump()))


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
    return _add(db, shelter_id, pet_id, HealthCheckup(**data.model_dump()))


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
