import uuid

from sqlalchemy.orm import Session

from app.domain.enums.pets import PetStatus
from app.domain.exceptions import PetNotArchivableError, PetNotEditableError
from app.exceptions import PetNotFoundError
from app.models import Pet
from app.repositories import pets as pet_repository
from app.rules import pets as pet_rules
from app.schemas.pet import (
    PetCreate,
    PetListParams,
    PetUpdate,
    ShelterPetListParams,
)


def list_public_pets(db: Session, params: PetListParams) -> tuple[list[Pet], int]:
    return pet_repository.list_public(
        db,
        status=params.status,
        species=params.species,
        size=params.size,
        sex=params.sex,
        min_age_months=params.min_age_months,
        max_age_months=params.max_age_months,
        limit=params.limit,
        offset=params.offset,
    )


def get_public_pet(db: Session, pet_id: uuid.UUID) -> Pet:
    pet = pet_repository.get_public(db, pet_id)
    if pet is None:
        raise PetNotFoundError
    return pet


def list_shelter_pets(
    db: Session, shelter_id: uuid.UUID, params: ShelterPetListParams
) -> tuple[list[Pet], int]:
    return pet_repository.list_for_shelter(
        db, shelter_id, status=params.status, limit=params.limit, offset=params.offset
    )


def get_shelter_pet(
    db: Session,
    shelter_id: uuid.UUID,
    pet_id: uuid.UUID,
    *,
    with_health: bool = False,
) -> Pet:
    pet = pet_repository.get_for_shelter(
        db, shelter_id, pet_id, with_health=with_health
    )
    if pet is None:
        raise PetNotFoundError
    return pet


def create_pet(db: Session, shelter_id: uuid.UUID, data: PetCreate) -> Pet:
    pet = Pet(shelter_id=shelter_id, **data.model_dump())
    db.add(pet)
    db.commit()
    db.refresh(pet)
    return pet


def _lock_pet(db: Session, shelter_id: uuid.UUID, pet_id: uuid.UUID) -> Pet:
    pet = pet_repository.get_for_shelter(db, shelter_id, pet_id, for_update=True)
    if pet is None:
        raise PetNotFoundError
    return pet


def update_pet(
    db: Session, shelter_id: uuid.UUID, pet_id: uuid.UUID, data: PetUpdate
) -> Pet:
    pet = _lock_pet(db, shelter_id, pet_id)
    if not pet_rules.can_edit(pet.status):
        db.rollback()
        raise PetNotEditableError
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(pet, field, value)
    db.commit()
    db.refresh(pet)
    return pet


def archive_pet(db: Session, shelter_id: uuid.UUID, pet_id: uuid.UUID) -> Pet:
    pet = _lock_pet(db, shelter_id, pet_id)
    if not pet_rules.can_archive(pet.status):
        db.rollback()
        raise PetNotArchivableError
    pet.status = PetStatus.ARCHIVED
    db.commit()
    db.refresh(pet)
    return pet
