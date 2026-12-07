import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date

import pytest
from sqlalchemy import event, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_health_record_service as health_service
from app.api.dependencies import get_pet_service as pet_service
from app.api.dependencies import get_user_service
from app.application.exceptions import (
    AlreadyOnboardedError,
    EmailAlreadyRegisteredError,
)
from app.application.schemas.health import VaccinationCreate
from app.application.schemas.pet import PetCreate, PetUpdate
from app.application.schemas.user import OnboardingRequest
from app.domain.entities.adoption_application import AdoptionApplication
from app.domain.entities.health import Vaccination
from app.domain.entities.user import User
from app.domain.enums.applications import HousingType
from app.domain.enums.users import UserRole
from app.domain.exceptions import InvalidHealthRecordError
from app.infrastructure.persistence.repositories import (
    SqlAlchemyAdoptionApplicationRepository,
    SqlAlchemyUserRepository,
)
from app.infrastructure.persistence.tables import shelters, vaccinations


@contextmanager
def recorded_statements(db: Session) -> Iterator[list[str]]:
    statements: list[str] = []

    def record(conn, cursor, statement, *args) -> None:
        if not statement.startswith(("SAVEPOINT", "RELEASE")):
            statements.append(" ".join(statement.split()))

    event.listen(db.get_bind(), "before_cursor_execute", record)
    try:
        yield statements
    finally:
        event.remove(db.get_bind(), "before_cursor_execute", record)


@pytest.fixture
def shelter(make_shelter) -> uuid.UUID:
    return make_shelter()


def new_pet(db: Session, shelter_id: uuid.UUID):
    return pet_service(db).create(
        shelter_id,
        PetCreate(name="Bella", species="dog", sex="female", size="medium"),
    )


def test_create_returns_generated_values_from_a_single_insert(db, shelter):
    with recorded_statements(db) as statements:
        pet = new_pet(db, shelter)

    assert len(statements) == 1, statements
    assert statements[0].startswith("INSERT INTO pets")
    assert "RETURNING pets.id, pets.created_at, pets.updated_at" in statements[0]
    assert pet.id is not None
    assert pet.created_at is not None and pet.updated_at is not None


def test_update_returns_updated_at_without_reloading_the_row(db, shelter):
    pet = new_pet(db, shelter)

    with recorded_statements(db) as statements:
        updated = pet_service(db).update(shelter, pet.id, PetUpdate(name="Max"))

    assert [s.split()[0] for s in statements] == ["SELECT", "UPDATE"], statements
    assert "FOR UPDATE" in statements[0]
    assert "updated_at=now()" in statements[1]
    assert statements[1].endswith("RETURNING pets.updated_at")
    assert updated.name == "Max"
    db.expire_all()
    assert db.get(type(pet), pet.id).updated_at == updated.updated_at


def test_shelter_profile_is_saved_with_the_users_id(db):
    user_id = uuid.uuid4()
    request = OnboardingRequest(
        display_name="Happy Paws",
        role="shelter",
        shelter={"city": "Lahore", "phone": "0300 0000000"},
    )

    user = get_user_service(db).onboard(user_id, f"{user_id}@example.test", request)

    assert user.created_at is not None
    assert user.shelter is not None
    assert user.shelter.user_id == user_id
    assert user.shelter.created_at is not None
    db.expire_all()
    reloaded = db.get(User, user_id)
    assert reloaded.shelter is not None
    assert reloaded.shelter.city == "Lahore"


def test_adopter_is_saved_without_a_shelter_profile(db):
    user_id = uuid.uuid4()
    request = OnboardingRequest(display_name="Ali", role="adopter")

    get_user_service(db).onboard(user_id, f"{user_id}@example.test", request)

    db.expire_all()
    assert db.get(User, user_id).shelter is None
    assert db.scalar(select(func.count()).where(shelters.c.user_id == user_id)) == 0


def vaccination_rows(db: Session, pet_id: uuid.UUID) -> int:
    return db.scalar(select(func.count()).where(vaccinations.c.pet_id == pet_id))


def test_validated_change_on_a_mapped_record_never_persists_the_copy(db, shelter):
    pet = new_pet(db, shelter)
    record = health_service(db).add_vaccination(
        shelter,
        pet.id,
        VaccinationCreate(vaccine_name="Rabies", administered_on=date(2026, 1, 10)),
    )

    record.change({"next_due_on": date(2026, 7, 10)})

    assert not db.new
    db.commit()
    assert vaccination_rows(db, pet.id) == 1
    db.expire_all()
    assert db.get(Vaccination, record.id).next_due_on == date(2026, 7, 10)


def test_rejected_change_on_a_mapped_record_leaves_session_clean(db, shelter):
    pet = new_pet(db, shelter)
    record = health_service(db).add_vaccination(
        shelter,
        pet.id,
        VaccinationCreate(
            vaccine_name="Rabies",
            administered_on=date(2026, 1, 10),
            next_due_on=date(2026, 2, 1),
        ),
    )

    with pytest.raises(InvalidHealthRecordError):
        record.change({"administered_on": date(2026, 7, 10)})

    assert not db.new
    assert not db.dirty
    assert record.administered_on == date(2026, 1, 10)
    assert vaccination_rows(db, pet.id) == 1


def test_user_repository_translates_only_recognised_duplicates(db):
    users = SqlAlchemyUserRepository(db)
    existing = User(
        id=uuid.uuid4(),
        email=f"{uuid.uuid4()}@example.test",
        display_name="Ali",
        role=UserRole.ADOPTER,
    )
    users.add(existing)
    db.commit()
    db.expunge_all()

    duplicate_id = User(
        id=existing.id,
        email=f"{uuid.uuid4()}@example.test",
        display_name="Twin",
        role=UserRole.ADOPTER,
    )
    with pytest.raises(AlreadyOnboardedError):
        users.add(duplicate_id)
    db.rollback()

    duplicate_email = User(
        id=uuid.uuid4(),
        email=existing.email,
        display_name="Copy",
        role=UserRole.ADOPTER,
    )
    with pytest.raises(EmailAlreadyRegisteredError):
        users.add(duplicate_email)
    db.rollback()


def test_user_repository_passes_through_unrecognised_integrity_errors(db):
    missing_name = User(
        id=uuid.uuid4(),
        email=f"{uuid.uuid4()}@example.test",
        display_name=None,
        role=UserRole.ADOPTER,
    )

    with pytest.raises(IntegrityError, match="display_name"):
        SqlAlchemyUserRepository(db).add(missing_name)
    db.rollback()


def test_adoption_repository_passes_through_unrecognised_integrity_errors(db, shelter):
    pet = new_pet(db, shelter)
    unknown_applicant = AdoptionApplication(
        pet_id=pet.id, applicant_id=uuid.uuid4(), housing_type=HousingType.HOUSE
    )

    with pytest.raises(
        IntegrityError, match="fk_adoption_applications_applicant_id_users"
    ):
        SqlAlchemyAdoptionApplicationRepository(db).add(unknown_applicant)
    db.rollback()
