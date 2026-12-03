import uuid

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflictError, NotFoundError
from app.models import Pet
from app.models.pet import PetStatus
from app.schemas.pet import (
    PetCreate,
    PetListParams,
    PetUpdate,
    ShelterPetListParams,
)

EDITABLE_STATUSES = {PetStatus.AVAILABLE, PetStatus.RESERVED}


class PetNotFoundError(NotFoundError):
    message = "Pet not found"


class PetNotEditableError(ConflictError):
    message = "Adopted or archived pets cannot be edited"


class PetNotArchivableError(ConflictError):
    message = "Only available pets can be archived"


def _paginate(
    db: Session, statement: Select, limit: int, offset: int
) -> tuple[list[Pet], int]:
    total = db.scalar(select(func.count()).select_from(statement.subquery()))
    items = db.scalars(
        statement.order_by(Pet.created_at.desc(), Pet.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return list(items), total


def list_public_pets(db: Session, params: PetListParams) -> tuple[list[Pet], int]:
    statement = select(Pet).where(Pet.status == params.status)
    if params.species is not None:
        statement = statement.where(Pet.species == params.species)
    if params.size is not None:
        statement = statement.where(Pet.size == params.size)
    if params.sex is not None:
        statement = statement.where(Pet.sex == params.sex)
    if params.min_age_months is not None:
        statement = statement.where(Pet.age_months >= params.min_age_months)
    if params.max_age_months is not None:
        statement = statement.where(Pet.age_months <= params.max_age_months)
    return _paginate(db, statement, params.limit, params.offset)


HEALTH_RECORDS = (selectinload(Pet.vaccinations), selectinload(Pet.health_checkups))


def get_public_pet(db: Session, pet_id: uuid.UUID) -> Pet:
    pet = db.scalar(
        select(Pet)
        .where(Pet.id == pet_id, Pet.status != PetStatus.ARCHIVED)
        .options(*HEALTH_RECORDS)
    )
    if pet is None:
        raise PetNotFoundError
    return pet


def list_shelter_pets(
    db: Session, shelter_id: uuid.UUID, params: ShelterPetListParams
) -> tuple[list[Pet], int]:
    statement = select(Pet).where(Pet.shelter_id == shelter_id)
    if params.status is not None:
        statement = statement.where(Pet.status == params.status)
    return _paginate(db, statement, params.limit, params.offset)


def get_shelter_pet(
    db: Session,
    shelter_id: uuid.UUID,
    pet_id: uuid.UUID,
    *,
    for_update: bool = False,
    with_health: bool = False,
) -> Pet:
    statement = select(Pet).where(Pet.id == pet_id, Pet.shelter_id == shelter_id)
    if for_update:
        statement = statement.with_for_update()
    if with_health:
        statement = statement.options(*HEALTH_RECORDS)
    pet = db.scalar(statement)
    if pet is None:
        raise PetNotFoundError
    return pet


def create_pet(db: Session, shelter_id: uuid.UUID, data: PetCreate) -> Pet:
    pet = Pet(shelter_id=shelter_id, **data.model_dump())
    db.add(pet)
    db.commit()
    db.refresh(pet)
    return pet


def update_pet(
    db: Session, shelter_id: uuid.UUID, pet_id: uuid.UUID, data: PetUpdate
) -> Pet:
    pet = get_shelter_pet(db, shelter_id, pet_id, for_update=True)
    if pet.status not in EDITABLE_STATUSES:
        db.rollback()
        raise PetNotEditableError
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(pet, field, value)
    db.commit()
    db.refresh(pet)
    return pet


def archive_pet(db: Session, shelter_id: uuid.UUID, pet_id: uuid.UUID) -> Pet:
    pet = get_shelter_pet(db, shelter_id, pet_id, for_update=True)
    if pet.status != PetStatus.AVAILABLE:
        db.rollback()
        raise PetNotArchivableError
    pet.status = PetStatus.ARCHIVED
    db.commit()
    db.refresh(pet)
    return pet
