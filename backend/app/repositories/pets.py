import uuid

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, selectinload

from app.domain.enums.pets import PetSex, PetSize, PetStatus, Species
from app.models import Pet

HEALTH_RECORDS = (selectinload(Pet.vaccinations), selectinload(Pet.health_checkups))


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
    statement = select(Pet).where(Pet.status == status)
    if species is not None:
        statement = statement.where(Pet.species == species)
    if size is not None:
        statement = statement.where(Pet.size == size)
    if sex is not None:
        statement = statement.where(Pet.sex == sex)
    if min_age_months is not None:
        statement = statement.where(Pet.age_months >= min_age_months)
    if max_age_months is not None:
        statement = statement.where(Pet.age_months <= max_age_months)
    return _paginate(db, statement, limit, offset)


def get_public(db: Session, pet_id: uuid.UUID) -> Pet | None:
    return db.scalar(
        select(Pet)
        .where(Pet.id == pet_id, Pet.status != PetStatus.ARCHIVED)
        .options(*HEALTH_RECORDS)
    )


def list_for_shelter(
    db: Session,
    shelter_id: uuid.UUID,
    *,
    status: PetStatus | None,
    limit: int,
    offset: int,
) -> tuple[list[Pet], int]:
    statement = select(Pet).where(Pet.shelter_id == shelter_id)
    if status is not None:
        statement = statement.where(Pet.status == status)
    return _paginate(db, statement, limit, offset)


def get_for_shelter(
    db: Session,
    shelter_id: uuid.UUID,
    pet_id: uuid.UUID,
    *,
    for_update: bool = False,
    with_health: bool = False,
) -> Pet | None:
    statement = select(Pet).where(Pet.id == pet_id, Pet.shelter_id == shelter_id)
    if for_update:
        statement = statement.with_for_update()
    if with_health:
        statement = statement.options(*HEALTH_RECORDS)
    return db.scalar(statement)
