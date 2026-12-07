import uuid

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, class_mapper, selectinload
from sqlalchemy.orm.interfaces import LoaderOption

from app.domain.entities.pet import Pet
from app.domain.enums.pets import PetSex, PetSize, PetStatus, Species
from app.infrastructure.persistence.tables import pets


def _health_records() -> tuple[LoaderOption, LoaderOption]:
    relationships = class_mapper(Pet).relationships
    return (
        selectinload(relationships["vaccinations"].class_attribute),
        selectinload(relationships["health_checkups"].class_attribute),
    )


def _paginate(
    db: Session, statement: Select, limit: int, offset: int
) -> tuple[list[Pet], int]:
    total = db.scalar(select(func.count()).select_from(statement.subquery()))
    items = db.scalars(
        statement.order_by(pets.c.created_at.desc(), pets.c.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return list(items), total


def list_public(
    db: Session,
    *,
    status: PetStatus,
    species: Species | None,
    size: PetSize | None,
    sex: PetSex | None,
    min_age_months: int | None,
    max_age_months: int | None,
    limit: int,
    offset: int,
) -> tuple[list[Pet], int]:
    statement = select(Pet).where(pets.c.status == status)
    if species is not None:
        statement = statement.where(pets.c.species == species)
    if size is not None:
        statement = statement.where(pets.c.size == size)
    if sex is not None:
        statement = statement.where(pets.c.sex == sex)
    if min_age_months is not None:
        statement = statement.where(pets.c.age_months >= min_age_months)
    if max_age_months is not None:
        statement = statement.where(pets.c.age_months <= max_age_months)
    return _paginate(db, statement, limit, offset)


def get_public(db: Session, pet_id: uuid.UUID) -> Pet | None:
    return db.scalar(
        select(Pet)
        .where(pets.c.id == pet_id, pets.c.status != PetStatus.ARCHIVED)
        .options(*_health_records())
    )


def list_for_shelter(
    db: Session,
    shelter_id: uuid.UUID,
    *,
    status: PetStatus | None,
    limit: int,
    offset: int,
) -> tuple[list[Pet], int]:
    statement = select(Pet).where(pets.c.shelter_id == shelter_id)
    if status is not None:
        statement = statement.where(pets.c.status == status)
    return _paginate(db, statement, limit, offset)


def get_for_shelter(
    db: Session,
    shelter_id: uuid.UUID,
    pet_id: uuid.UUID,
    *,
    for_update: bool = False,
    with_health: bool = False,
) -> Pet | None:
    statement = select(Pet).where(pets.c.id == pet_id, pets.c.shelter_id == shelter_id)
    if for_update:
        statement = statement.with_for_update()
    if with_health:
        statement = statement.options(*_health_records())
    return db.scalar(statement)
