from uuid import UUID

import psycopg
from sqlalchemy import Select, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, class_mapper, selectinload
from sqlalchemy.orm.interfaces import LoaderOption

from app.application.exceptions import (
    AlreadyOnboardedError,
    EmailAlreadyRegisteredError,
)
from app.application.schemas.pet import PetListParams, ShelterPetListParams
from app.domain.entities.health import HealthCheckup, Vaccination
from app.domain.entities.pet import Pet
from app.domain.entities.user import User
from app.domain.enums.pets import PetStatus
from app.infrastructure.persistence.tables import health_checkups, pets, vaccinations


def _health_records() -> tuple[LoaderOption, LoaderOption]:
    relationships = class_mapper(Pet).relationships
    return (
        selectinload(relationships["vaccinations"].class_attribute),
        selectinload(relationships["health_checkups"].class_attribute),
    )


class SqlAlchemyUserRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, user_id: UUID) -> User | None:
        return self.session.get(User, user_id)

    def add(self, user: User) -> None:
        self.session.add(user)
        try:
            self.session.flush()
        except IntegrityError as exc:
            constraint = (
                exc.orig.diag.constraint_name
                if isinstance(exc.orig, psycopg.Error)
                else None
            )
            if constraint == "pk_users":
                raise AlreadyOnboardedError from exc
            if constraint == "uq_users_email":
                raise EmailAlreadyRegisteredError from exc
            raise


class SqlAlchemyPetRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, pet: Pet) -> None:
        self.session.add(pet)

    def list_public(self, params: PetListParams) -> tuple[list[Pet], int]:
        statement = select(Pet).where(pets.c.status == params.status)
        if params.species is not None:
            statement = statement.where(pets.c.species == params.species)
        if params.size is not None:
            statement = statement.where(pets.c.size == params.size)
        if params.sex is not None:
            statement = statement.where(pets.c.sex == params.sex)
        if params.min_age_months is not None:
            statement = statement.where(pets.c.age_months >= params.min_age_months)
        if params.max_age_months is not None:
            statement = statement.where(pets.c.age_months <= params.max_age_months)
        return self._page(statement, params.limit, params.offset)

    def get_public(self, pet_id: UUID) -> Pet | None:
        return self.session.scalar(
            select(Pet)
            .where(pets.c.id == pet_id, pets.c.status != PetStatus.ARCHIVED)
            .options(*_health_records())
        )

    def list_for_shelter(
        self, shelter_id: UUID, params: ShelterPetListParams
    ) -> tuple[list[Pet], int]:
        statement = select(Pet).where(pets.c.shelter_id == shelter_id)
        if params.status is not None:
            statement = statement.where(pets.c.status == params.status)
        return self._page(statement, params.limit, params.offset)

    def get_for_shelter(
        self,
        shelter_id: UUID,
        pet_id: UUID,
        *,
        lock: bool = False,
        with_health: bool = False,
    ) -> Pet | None:
        statement = select(Pet).where(
            pets.c.id == pet_id, pets.c.shelter_id == shelter_id
        )
        if lock:
            statement = statement.with_for_update()
        if with_health:
            statement = statement.options(*_health_records())
        return self.session.scalar(statement)

    def _page(
        self, statement: Select[Pet], limit: int, offset: int
    ) -> tuple[list[Pet], int]:
        total = self.session.execute(
            select(func.count()).select_from(statement.subquery())
        ).scalar_one()
        items = self.session.scalars(
            statement.order_by(pets.c.created_at.desc(), pets.c.id.desc())
            .limit(limit)
            .offset(offset)
        ).all()
        return list(items), total


class SqlAlchemyHealthRecordRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, record: Vaccination | HealthCheckup) -> None:
        self.session.add(record)

    def get_vaccination(self, pet_id: UUID, vaccination_id: UUID) -> Vaccination | None:
        return self.session.scalar(
            select(Vaccination).where(
                vaccinations.c.id == vaccination_id, vaccinations.c.pet_id == pet_id
            )
        )

    def get_checkup(self, pet_id: UUID, checkup_id: UUID) -> HealthCheckup | None:
        return self.session.scalar(
            select(HealthCheckup).where(
                health_checkups.c.id == checkup_id, health_checkups.c.pet_id == pet_id
            )
        )

    def delete(self, record: Vaccination | HealthCheckup) -> None:
        self.session.delete(record)
