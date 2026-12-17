from collections.abc import Collection
from datetime import date
from uuid import UUID

import psycopg
from sqlalchemy import (
    ColumnElement,
    Select,
    String,
    and_,
    case,
    cast,
    delete,
    func,
    literal,
    select,
)
from sqlalchemy.dialects.postgresql import distinct_on, insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, class_mapper, joinedload, selectinload
from sqlalchemy.orm.interfaces import LoaderOption

from app.application.exceptions import (
    AlreadyOnboardedError,
    DuplicateAdoptionApplicationError,
    EmailAlreadyRegisteredError,
)
from app.application.schemas.adoption_application import ShelterApplicationListParams
from app.application.schemas.dashboard import (
    ApplicationStatusCounts,
    OverdueVaccination,
    PetStatusCounts,
    UpcomingCheckup,
)
from app.application.schemas.pet import PetListParams, ShelterPetListParams
from app.domain.entities.adoption_application import AdoptionApplication
from app.domain.entities.health import HealthCheckup, Vaccination
from app.domain.entities.pet import Pet
from app.domain.entities.user import User
from app.domain.enums.applications import ApplicationStatus
from app.domain.enums.pets import PetStatus
from app.domain.exceptions import InvalidApplicationTransitionError
from app.infrastructure.persistence.tables import (
    adoption_applications,
    favourites,
    health_checkups,
    pets,
    vaccinations,
)


def _shelter() -> LoaderOption:
    return joinedload(class_mapper(User).relationships["shelter"].class_attribute)


def _photos() -> LoaderOption:
    return selectinload(class_mapper(Pet).relationships["photos"].class_attribute)


def _health_records() -> tuple[LoaderOption, LoaderOption]:
    relationships = class_mapper(Pet).relationships
    return (
        selectinload(relationships["vaccinations"].class_attribute),
        selectinload(relationships["health_checkups"].class_attribute),
    )


def _constraint_name(exc: IntegrityError) -> str | None:
    if isinstance(exc.orig, psycopg.Error):
        return exc.orig.diag.constraint_name
    return None


def _locked[T](statement: Select[T]) -> Select[T]:
    return statement.with_for_update().execution_options(populate_existing=True)


def _page[T](
    session: Session,
    statement: Select[T],
    order_by: tuple[ColumnElement[object], ...],
    limit: int,
    offset: int,
    options: tuple[LoaderOption, ...] = (),
) -> tuple[list[T], int]:
    total = session.execute(
        select(func.count()).select_from(statement.subquery())
    ).scalar_one()
    items = session.scalars(
        statement.order_by(*order_by).options(*options).limit(limit).offset(offset)
    ).all()
    return list(items), total


PET_ORDER = (pets.c.created_at.desc(), pets.c.id.desc())
APPLICATION_ORDER = (
    adoption_applications.c.created_at.desc(),
    adoption_applications.c.id.desc(),
)
ONE_PENDING_PER_APPLICANT = "uq_adoption_applications_one_pending_per_applicant"
ONE_APPROVED_PER_PET = "uq_adoption_applications_one_approved_per_pet"


class SqlAlchemyUserRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, user_id: UUID) -> User | None:
        return self.session.get(User, user_id, options=(_shelter(),))

    def add(self, user: User) -> None:
        self.session.add(user)
        try:
            self.session.flush()
        except IntegrityError as exc:
            constraint = _constraint_name(exc)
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

    def get(self, pet_id: UUID, *, lock: bool = False) -> Pet | None:
        statement = select(Pet).where(pets.c.id == pet_id)
        return self.session.scalar(_locked(statement) if lock else statement)

    def list_adopted_by(self, adopter_id: UUID) -> list[Pet]:
        return list(
            self.session.scalars(
                select(Pet)
                .where(
                    pets.c.adopter_id == adopter_id,
                    pets.c.status == PetStatus.ADOPTED,
                )
                .order_by(pets.c.adopted_at.desc(), pets.c.id.desc())
                .options(_photos())
            )
        )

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
        return _page(
            self.session,
            statement,
            PET_ORDER,
            params.limit,
            params.offset,
            (_photos(),),
        )

    def get_public(self, pet_id: UUID) -> Pet | None:
        return self.session.scalar(
            select(Pet)
            .where(pets.c.id == pet_id, pets.c.status != PetStatus.ARCHIVED)
            .options(_photos(), *_health_records())
        )

    def list_for_shelter(
        self, shelter_id: UUID, params: ShelterPetListParams
    ) -> tuple[list[Pet], int]:
        statement = select(Pet).where(pets.c.shelter_id == shelter_id)
        if params.status is not None:
            statement = statement.where(pets.c.status == params.status)
        return _page(
            self.session,
            statement,
            PET_ORDER,
            params.limit,
            params.offset,
            (_photos(),),
        )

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
            statement = _locked(statement)
        if with_health:
            statement = statement.options(_photos(), *_health_records())
        return self.session.scalar(statement)


class SqlAlchemyPhotoRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def flush(self) -> None:
        self.session.flush()


class SqlAlchemyFavouriteRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, user_id: UUID, pet_id: UUID) -> None:
        self.session.execute(
            insert(favourites)
            .values(user_id=user_id, pet_id=pet_id)
            .on_conflict_do_nothing(
                index_elements=[favourites.c.user_id, favourites.c.pet_id]
            )
        )

    def remove(self, user_id: UUID, pet_id: UUID) -> None:
        self.session.execute(
            delete(favourites).where(
                favourites.c.user_id == user_id, favourites.c.pet_id == pet_id
            )
        )

    def list_pets(self, user_id: UUID) -> list[Pet]:
        return list(
            self.session.scalars(
                select(Pet)
                .join(favourites, favourites.c.pet_id == pets.c.id)
                .where(
                    favourites.c.user_id == user_id,
                    pets.c.status != PetStatus.ARCHIVED,
                )
                .order_by(favourites.c.created_at.desc(), pets.c.id.desc())
                .options(_photos())
            )
        )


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


def _application_summaries(*names: str) -> tuple[LoaderOption, ...]:
    relationships = class_mapper(AdoptionApplication).relationships
    return tuple(selectinload(relationships[name].class_attribute) for name in names)


class SqlAlchemyAdoptionApplicationRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, application: AdoptionApplication) -> None:
        self.session.add(application)
        self.flush()

    def flush(self) -> None:
        try:
            self.session.flush()
        except IntegrityError as exc:
            constraint = _constraint_name(exc)
            if constraint == ONE_PENDING_PER_APPLICANT:
                raise DuplicateAdoptionApplicationError from exc
            if constraint == ONE_APPROVED_PER_PET:
                raise InvalidApplicationTransitionError(
                    "This pet already has an approved application"
                ) from exc
            raise

    def pet_id_of(
        self, application_id: UUID, *, applicant_id: UUID | None = None
    ) -> UUID | None:
        statement = select(adoption_applications.c.pet_id).where(
            adoption_applications.c.id == application_id
        )
        if applicant_id is not None:
            statement = statement.where(
                adoption_applications.c.applicant_id == applicant_id
            )
        return self.session.scalar(statement)

    def get(
        self, application_id: UUID, *, lock: bool = False
    ) -> AdoptionApplication | None:
        statement = select(AdoptionApplication).where(
            adoption_applications.c.id == application_id
        )
        return self.session.scalar(_locked(statement) if lock else statement)

    def get_approved_for_pet(
        self, pet_id: UUID, *, lock: bool = False
    ) -> AdoptionApplication | None:
        statement = select(AdoptionApplication).where(
            adoption_applications.c.pet_id == pet_id,
            adoption_applications.c.status == ApplicationStatus.APPROVED,
        )
        return self.session.scalar(_locked(statement) if lock else statement)

    def list_pending_for_pet(
        self, pet_id: UUID, *, lock: bool = False
    ) -> list[AdoptionApplication]:
        statement = (
            select(AdoptionApplication)
            .where(
                adoption_applications.c.pet_id == pet_id,
                adoption_applications.c.status == ApplicationStatus.PENDING,
            )
            .order_by(adoption_applications.c.created_at, adoption_applications.c.id)
        )
        return list(self.session.scalars(_locked(statement) if lock else statement))

    def list_for_applicant(self, applicant_id: UUID) -> list[AdoptionApplication]:
        return list(
            self.session.scalars(
                select(AdoptionApplication)
                .where(adoption_applications.c.applicant_id == applicant_id)
                .order_by(*APPLICATION_ORDER)
                .options(*_application_summaries("pet"))
            )
        )

    def list_for_shelter(
        self, shelter_id: UUID, params: ShelterApplicationListParams
    ) -> tuple[list[AdoptionApplication], int]:
        statement = (
            select(AdoptionApplication)
            .join(pets, pets.c.id == adoption_applications.c.pet_id)
            .where(pets.c.shelter_id == shelter_id)
        )
        if params.status is not None:
            statement = statement.where(adoption_applications.c.status == params.status)
        if params.pet_id is not None:
            statement = statement.where(adoption_applications.c.pet_id == params.pet_id)
        return _page(
            self.session,
            statement,
            APPLICATION_ORDER,
            params.limit,
            params.offset,
            _application_summaries("pet", "applicant"),
        )


class SqlAlchemyShelterDashboardRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def pet_counts(self, shelter_id: UUID) -> PetStatusCounts:
        rows = self.session.execute(
            select(pets.c.status, func.count())
            .where(pets.c.shelter_id == shelter_id)
            .group_by(pets.c.status)
        )
        return PetStatusCounts(**{str(status): count for status, count in rows})

    def application_counts(self, shelter_id: UUID) -> ApplicationStatusCounts:
        bucket = case(
            (
                and_(
                    adoption_applications.c.status == ApplicationStatus.APPROVED,
                    pets.c.status == PetStatus.ADOPTED,
                ),
                literal("adopted"),
            ),
            else_=cast(adoption_applications.c.status, String),
        ).label("bucket")
        rows = self.session.execute(
            select(bucket, func.count())
            .select_from(
                adoption_applications.join(
                    pets, pets.c.id == adoption_applications.c.pet_id
                )
            )
            .where(pets.c.shelter_id == shelter_id)
            .group_by(bucket)
        )
        return ApplicationStatusCounts(**{name: count for name, count in rows})

    def upcoming_checkups(
        self,
        shelter_id: UUID,
        *,
        pet_statuses: Collection[PetStatus],
        as_of: date,
        due_by: date,
        limit: int,
    ) -> list[UpcomingCheckup]:
        latest = (
            select(
                health_checkups.c.pet_id,
                health_checkups.c.checkup_date,
                health_checkups.c.next_checkup_date,
            )
            .select_from(
                health_checkups.join(pets, pets.c.id == health_checkups.c.pet_id)
            )
            .where(pets.c.shelter_id == shelter_id, pets.c.status.in_(pet_statuses))
            .ext(distinct_on(health_checkups.c.pet_id))
            .order_by(
                health_checkups.c.pet_id,
                health_checkups.c.checkup_date.desc(),
                health_checkups.c.created_at.desc(),
                health_checkups.c.id.desc(),
            )
            .cte("latest_checkups")
        )
        rows = self.session.execute(
            select(
                latest.c.pet_id,
                pets.c.name.label("pet_name"),
                pets.c.status.label("pet_status"),
                latest.c.checkup_date.label("last_checkup_date"),
                latest.c.next_checkup_date,
                (latest.c.next_checkup_date < as_of).label("overdue"),
            )
            .select_from(latest.join(pets, pets.c.id == latest.c.pet_id))
            .where(
                latest.c.next_checkup_date.is_not(None),
                latest.c.next_checkup_date <= due_by,
            )
            .order_by(latest.c.next_checkup_date, pets.c.name, latest.c.pet_id)
            .limit(limit)
        ).mappings()
        return [UpcomingCheckup.model_validate(row) for row in rows]

    def overdue_vaccinations(
        self,
        shelter_id: UUID,
        *,
        pet_statuses: Collection[PetStatus],
        as_of: date,
        limit: int,
    ) -> list[OverdueVaccination]:
        vaccine = func.lower(func.btrim(vaccinations.c.vaccine_name))
        latest = (
            select(
                vaccinations.c.pet_id,
                vaccinations.c.vaccine_name,
                vaccinations.c.administered_on,
                vaccinations.c.next_due_on,
            )
            .select_from(vaccinations.join(pets, pets.c.id == vaccinations.c.pet_id))
            .where(pets.c.shelter_id == shelter_id, pets.c.status.in_(pet_statuses))
            .ext(distinct_on(vaccinations.c.pet_id, vaccine))
            .order_by(
                vaccinations.c.pet_id,
                vaccine,
                vaccinations.c.administered_on.desc(),
                vaccinations.c.created_at.desc(),
                vaccinations.c.id.desc(),
            )
            .cte("latest_vaccinations")
        )
        rows = self.session.execute(
            select(
                latest.c.pet_id,
                pets.c.name.label("pet_name"),
                latest.c.vaccine_name,
                latest.c.administered_on,
                latest.c.next_due_on,
            )
            .select_from(latest.join(pets, pets.c.id == latest.c.pet_id))
            .where(latest.c.next_due_on < as_of)
            .order_by(latest.c.next_due_on, pets.c.name, latest.c.pet_id)
            .limit(limit)
        ).mappings()
        return [OverdueVaccination.model_validate(row) for row in rows]
