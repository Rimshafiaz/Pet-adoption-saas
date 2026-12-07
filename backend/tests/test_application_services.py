import uuid
from datetime import date
from uuid import UUID

import pytest

from app.application.exceptions import (
    AlreadyOnboardedError,
    EmailAlreadyRegisteredError,
    EmailRequiredError,
    HealthRecordNotFoundError,
    PetNotFoundError,
)
from app.application.schemas.adoption_application import ShelterApplicationListParams
from app.application.schemas.health import VaccinationCreate, VaccinationUpdate
from app.application.schemas.pet import (
    PetCreate,
    PetListParams,
    PetUpdate,
    ShelterPetListParams,
)
from app.application.schemas.user import OnboardingRequest
from app.application.services.health import HealthRecordService
from app.application.services.pets import PetService
from app.application.services.users import UserService
from app.domain.entities.adoption_application import AdoptionApplication
from app.domain.entities.health import HealthCheckup, Vaccination
from app.domain.entities.pet import Pet
from app.domain.entities.user import User
from app.domain.enums.pets import PetSex, PetSize, PetStatus, Species
from app.domain.exceptions import (
    InvalidHealthRecordError,
    PetHealthLockedError,
    PetNotArchivableError,
    PetNotEditableError,
)

SHELTER = uuid.uuid4()


class InMemoryPetRepository:
    def __init__(self, *pets: Pet, error: Exception | None = None) -> None:
        self.pets = {pet.id: pet for pet in pets}
        self.added: list[Pet] = []
        self.lock_requests: list[UUID] = []
        self.error = error

    def add(self, pet: Pet) -> None:
        self.added.append(pet)

    def list_public(self, params: PetListParams) -> tuple[list[Pet], int]:
        items = [pet for pet in self.pets.values() if pet.status == params.status]
        return items, len(items)

    def get_public(self, pet_id: UUID) -> Pet | None:
        pet = self.pets.get(pet_id)
        return pet if pet and pet.status != PetStatus.ARCHIVED else None

    def list_for_shelter(
        self, shelter_id: UUID, params: ShelterPetListParams
    ) -> tuple[list[Pet], int]:
        items = [pet for pet in self.pets.values() if pet.shelter_id == shelter_id]
        return items, len(items)

    def get(self, pet_id: UUID, *, lock: bool = False) -> Pet | None:
        if self.error is not None:
            raise self.error
        if lock:
            self.lock_requests.append(pet_id)
        return self.pets.get(pet_id)

    def list_adopted_by(self, adopter_id: UUID) -> list[Pet]:
        return [pet for pet in self.pets.values() if pet.adopter_id == adopter_id]

    def get_for_shelter(
        self,
        shelter_id: UUID,
        pet_id: UUID,
        *,
        lock: bool = False,
        with_health: bool = False,
    ) -> Pet | None:
        if self.error is not None:
            raise self.error
        pet = self.pets.get(pet_id)
        if pet is None or pet.shelter_id != shelter_id:
            return None
        if lock:
            self.lock_requests.append(pet_id)
        return pet


class InMemoryHealthRecordRepository:
    def __init__(self, *records: Vaccination | HealthCheckup) -> None:
        self.records = {record.id: record for record in records}
        self.added: list[Vaccination | HealthCheckup] = []
        self.deleted: list[Vaccination | HealthCheckup] = []

    def add(self, record: Vaccination | HealthCheckup) -> None:
        self.added.append(record)

    def get_vaccination(self, pet_id: UUID, vaccination_id: UUID) -> Vaccination | None:
        record = self.records.get(vaccination_id)
        if isinstance(record, Vaccination) and record.pet_id == pet_id:
            return record
        return None

    def get_checkup(self, pet_id: UUID, checkup_id: UUID) -> HealthCheckup | None:
        record = self.records.get(checkup_id)
        if isinstance(record, HealthCheckup) and record.pet_id == pet_id:
            return record
        return None

    def delete(self, record: Vaccination | HealthCheckup) -> None:
        self.deleted.append(record)


class InMemoryAdoptionApplicationRepository:
    def __init__(
        self,
        *applications: AdoptionApplication,
        add_error: Exception | None = None,
        flush_error: Exception | None = None,
    ) -> None:
        self.applications = {
            application.id: application for application in applications
        }
        self.added: list[AdoptionApplication] = []
        self.add_error = add_error
        self.flush_error = flush_error
        self.flushes = 0

    def add(self, application: AdoptionApplication) -> None:
        if self.add_error is not None:
            raise self.add_error
        self.added.append(application)

    def flush(self) -> None:
        self.flushes += 1
        if self.flush_error is not None:
            raise self.flush_error

    def pet_id_of(
        self, application_id: UUID, *, applicant_id: UUID | None = None
    ) -> UUID | None:
        application = self.applications.get(application_id)
        if application is None or applicant_id not in (None, application.applicant_id):
            return None
        return application.pet_id

    def get(
        self, application_id: UUID, *, lock: bool = False
    ) -> AdoptionApplication | None:
        return self.applications.get(application_id)

    def get_approved_for_pet(
        self, pet_id: UUID, *, lock: bool = False
    ) -> AdoptionApplication | None:
        return next(
            (
                a
                for a in self.applications.values()
                if a.pet_id == pet_id and a.is_approved
            ),
            None,
        )

    def list_pending_for_pet(
        self, pet_id: UUID, *, lock: bool = False
    ) -> list[AdoptionApplication]:
        return [
            a for a in self.applications.values() if a.pet_id == pet_id and a.is_pending
        ]

    def list_for_applicant(self, applicant_id: UUID) -> list[AdoptionApplication]:
        return [a for a in self.applications.values() if a.applicant_id == applicant_id]

    def list_for_shelter(
        self, shelter_id: UUID, params: ShelterApplicationListParams
    ) -> tuple[list[AdoptionApplication], int]:
        items = list(self.applications.values())
        return items, len(items)


class FakeUnitOfWork:
    def __init__(self, commit_error: Exception | None = None) -> None:
        self.commits = 0
        self.rollbacks = 0
        self.commit_error = commit_error

    def commit(self) -> None:
        self.commits += 1
        if self.commit_error is not None:
            raise self.commit_error

    def rollback(self) -> None:
        self.rollbacks += 1


def stored_pet(status: PetStatus = PetStatus.AVAILABLE) -> Pet:
    pet = Pet(
        shelter_id=SHELTER,
        name="Biscuit",
        species=Species.DOG,
        sex=PetSex.MALE,
        size=PetSize.MEDIUM,
        status=status,
    )
    pet.id = uuid.uuid4()
    return pet


def stored_vaccination(pet: Pet, **fields) -> Vaccination:
    record = Vaccination(
        pet_id=pet.id,
        vaccine_name="Rabies",
        administered_on=date(2026, 1, 10),
        **fields,
    )
    record.id = uuid.uuid4()
    return record


def test_update_locks_the_pet_applies_changes_and_commits_once():
    pet = stored_pet()
    pets, uow = InMemoryPetRepository(pet), FakeUnitOfWork()

    PetService(pets, InMemoryAdoptionApplicationRepository(), uow).update(
        SHELTER, pet.id, PetUpdate(name="Max")
    )

    assert pet.name == "Max"
    assert pets.lock_requests == [pet.id]
    assert (uow.commits, uow.rollbacks) == (1, 0)


def test_update_of_adopted_pet_rolls_back_without_committing():
    pet = stored_pet(PetStatus.ADOPTED)
    uow = FakeUnitOfWork()

    with pytest.raises(PetNotEditableError):
        PetService(
            InMemoryPetRepository(pet), InMemoryAdoptionApplicationRepository(), uow
        ).update(SHELTER, pet.id, PetUpdate(name="Max"))

    assert pet.name == "Biscuit"
    assert (uow.commits, uow.rollbacks) == (0, 1)


def test_archive_of_reserved_pet_rolls_back_without_committing():
    pet = stored_pet(PetStatus.RESERVED)
    uow = FakeUnitOfWork()

    with pytest.raises(PetNotArchivableError):
        PetService(
            InMemoryPetRepository(pet), InMemoryAdoptionApplicationRepository(), uow
        ).archive(SHELTER, pet.id)

    assert pet.status == PetStatus.RESERVED
    assert (uow.commits, uow.rollbacks) == (0, 1)


def test_another_shelters_pet_is_not_found_and_rolled_back():
    pet = stored_pet()
    uow = FakeUnitOfWork()

    with pytest.raises(PetNotFoundError):
        PetService(
            InMemoryPetRepository(pet), InMemoryAdoptionApplicationRepository(), uow
        ).archive(uuid.uuid4(), pet.id)

    assert pet.status == PetStatus.AVAILABLE
    assert (uow.commits, uow.rollbacks) == (0, 1)


def test_commit_failure_rolls_back_and_propagates_the_original_error():
    pet = stored_pet()
    failure = RuntimeError("connection lost during commit")
    uow = FakeUnitOfWork(commit_error=failure)

    with pytest.raises(RuntimeError) as raised:
        PetService(
            InMemoryPetRepository(pet), InMemoryAdoptionApplicationRepository(), uow
        ).archive(SHELTER, pet.id)

    assert raised.value is failure
    assert (uow.commits, uow.rollbacks) == (1, 1)


def test_unexpected_repository_error_rolls_back():
    uow = FakeUnitOfWork()
    pets = InMemoryPetRepository(error=ConnectionError("database unavailable"))

    with pytest.raises(ConnectionError):
        PetService(pets, InMemoryAdoptionApplicationRepository(), uow).update(
            SHELTER, uuid.uuid4(), PetUpdate(name="Max")
        )

    assert (uow.commits, uow.rollbacks) == (0, 1)


def test_create_adds_the_pet_and_commits():
    pets, uow = InMemoryPetRepository(), FakeUnitOfWork()

    pet = PetService(pets, InMemoryAdoptionApplicationRepository(), uow).create(
        SHELTER, PetCreate(name="Bella", species="cat", sex="female", size="small")
    )

    assert pets.added == [pet]
    assert pet.shelter_id == SHELTER
    assert pet.status == PetStatus.AVAILABLE
    assert (uow.commits, uow.rollbacks) == (1, 0)


def test_failed_create_commit_rolls_back():
    uow = FakeUnitOfWork(commit_error=RuntimeError("unique violation"))

    with pytest.raises(RuntimeError):
        PetService(
            InMemoryPetRepository(), InMemoryAdoptionApplicationRepository(), uow
        ).create(
            SHELTER, PetCreate(name="Bella", species="cat", sex="female", size="small")
        )

    assert (uow.commits, uow.rollbacks) == (1, 1)


def health_service(
    pet: Pet, *records: Vaccination | HealthCheckup, uow: FakeUnitOfWork
) -> tuple[HealthRecordService, InMemoryHealthRecordRepository]:
    store = InMemoryHealthRecordRepository(*records)
    return HealthRecordService(InMemoryPetRepository(pet), store, uow), store


@pytest.mark.parametrize("status", [PetStatus.ADOPTED, PetStatus.ARCHIVED])
def test_health_record_is_not_added_to_a_locked_pet(status):
    pet = stored_pet(status)
    uow = FakeUnitOfWork()
    service, store = health_service(pet, uow=uow)

    with pytest.raises(PetHealthLockedError):
        service.add_vaccination(
            SHELTER,
            pet.id,
            VaccinationCreate(vaccine_name="Rabies", administered_on=date(2026, 1, 10)),
        )

    assert store.added == []
    assert (uow.commits, uow.rollbacks) == (0, 1)


def test_invalid_merged_dates_roll_back_and_leave_the_record_unchanged():
    pet = stored_pet()
    record = stored_vaccination(pet, next_due_on=date(2026, 2, 1))
    uow = FakeUnitOfWork()
    service, _ = health_service(pet, record, uow=uow)

    with pytest.raises(InvalidHealthRecordError):
        service.update_vaccination(
            SHELTER,
            pet.id,
            record.id,
            VaccinationUpdate(administered_on=date(2026, 3, 1)),
        )

    assert record.administered_on == date(2026, 1, 10)
    assert (uow.commits, uow.rollbacks) == (0, 1)


def test_record_of_another_pet_is_not_found_and_rolled_back():
    pet, other_pet = stored_pet(), stored_pet()
    record = stored_vaccination(other_pet)
    uow = FakeUnitOfWork()
    service, _ = health_service(pet, record, uow=uow)

    with pytest.raises(HealthRecordNotFoundError):
        service.delete_vaccination(SHELTER, pet.id, record.id)

    assert (uow.commits, uow.rollbacks) == (0, 1)


def test_valid_record_update_commits_once():
    pet = stored_pet(PetStatus.RESERVED)
    record = stored_vaccination(pet)
    uow = FakeUnitOfWork()
    service, _ = health_service(pet, record, uow=uow)

    service.update_vaccination(
        SHELTER, pet.id, record.id, VaccinationUpdate(next_due_on=date(2026, 7, 10))
    )

    assert record.next_due_on == date(2026, 7, 10)
    assert (uow.commits, uow.rollbacks) == (1, 0)


def test_failed_delete_commit_rolls_back():
    pet = stored_pet()
    record = stored_vaccination(pet)
    uow = FakeUnitOfWork(commit_error=RuntimeError("connection lost"))
    service, store = health_service(pet, record, uow=uow)

    with pytest.raises(RuntimeError):
        service.delete_vaccination(SHELTER, pet.id, record.id)

    assert store.deleted == [record]
    assert (uow.commits, uow.rollbacks) == (1, 1)


class InMemoryUserRepository:
    def __init__(
        self,
        events: list[str],
        *users: User,
        add_error: Exception | None = None,
        stored_after_rollback: User | None = None,
    ) -> None:
        self.events = events
        self.users = {user.id: user for user in users}
        self.add_error = add_error
        self.stored_after_rollback = stored_after_rollback
        self.added: list[User] = []

    def get(self, user_id: UUID) -> User | None:
        self.events.append("get")
        if "rollback" in self.events and self.stored_after_rollback is not None:
            return self.stored_after_rollback
        return self.users.get(user_id)

    def add(self, user: User) -> None:
        self.events.append("add")
        if self.add_error is not None:
            raise self.add_error
        self.added.append(user)


class RecordingUnitOfWork(FakeUnitOfWork):
    def __init__(self, events: list[str], commit_error: Exception | None = None):
        super().__init__(commit_error)
        self.events = events

    def commit(self) -> None:
        self.events.append("commit")
        super().commit()

    def rollback(self) -> None:
        self.events.append("rollback")
        super().rollback()


SHELTER_SIGNUP = OnboardingRequest(
    display_name="Happy Paws", role="shelter", shelter={"city": "Lahore"}
)


def existing_user(user_id: UUID) -> User:
    return User(
        id=user_id, email="taken@example.test", display_name="Ali", role="adopter"
    )


def onboarding(**repository_options) -> tuple[UserService, list[str]]:
    events: list[str] = []
    users = InMemoryUserRepository(events, **repository_options)
    return UserService(users, RecordingUnitOfWork(events)), events


def test_onboarding_creates_the_user_with_profile_and_commits():
    service, events = onboarding()
    user_id = uuid.uuid4()

    user = service.onboard(user_id, "paws@example.test", SHELTER_SIGNUP)

    assert user.id == user_id
    assert user.shelter is not None and user.shelter.city == "Lahore"
    assert events == ["get", "add", "commit"]


def test_onboarding_requires_an_email_claim_before_touching_storage():
    service, events = onboarding()

    with pytest.raises(EmailRequiredError):
        service.onboard(uuid.uuid4(), None, SHELTER_SIGNUP)

    assert events == []


def test_onboarding_twice_is_rejected_without_writing():
    user_id = uuid.uuid4()
    events: list[str] = []
    service = UserService(
        InMemoryUserRepository(events, existing_user(user_id)),
        RecordingUnitOfWork(events),
    )

    with pytest.raises(AlreadyOnboardedError):
        service.onboard(user_id, "paws@example.test", SHELTER_SIGNUP)

    assert events == ["get"]


def test_primary_key_collision_rolls_back_without_a_fallback_query():
    service, events = onboarding(add_error=AlreadyOnboardedError())

    with pytest.raises(AlreadyOnboardedError):
        service.onboard(uuid.uuid4(), "paws@example.test", SHELTER_SIGNUP)

    assert events == ["get", "add", "rollback"]


def test_email_taken_by_another_account_rolls_back_then_rechecks():
    service, events = onboarding(add_error=EmailAlreadyRegisteredError())

    with pytest.raises(EmailAlreadyRegisteredError):
        service.onboard(uuid.uuid4(), "taken@example.test", SHELTER_SIGNUP)

    assert events == ["get", "add", "rollback", "get"]


def test_concurrent_onboarding_of_the_same_user_is_reported_as_already_onboarded():
    user_id = uuid.uuid4()
    service, events = onboarding(
        add_error=EmailAlreadyRegisteredError(),
        stored_after_rollback=existing_user(user_id),
    )

    with pytest.raises(AlreadyOnboardedError):
        service.onboard(user_id, "taken@example.test", SHELTER_SIGNUP)

    assert events == ["get", "add", "rollback", "get"]


def test_unrecognised_storage_error_rolls_back_and_is_not_translated():
    failure = RuntimeError("foreign key violation")
    service, events = onboarding(add_error=failure)

    with pytest.raises(RuntimeError) as raised:
        service.onboard(uuid.uuid4(), "paws@example.test", SHELTER_SIGNUP)

    assert raised.value is failure
    assert events == ["get", "add", "rollback"]


def test_onboarding_commit_failure_rolls_back():
    events: list[str] = []
    service = UserService(
        InMemoryUserRepository(events),
        RecordingUnitOfWork(events, commit_error=RuntimeError("connection lost")),
    )

    with pytest.raises(RuntimeError):
        service.onboard(uuid.uuid4(), "paws@example.test", SHELTER_SIGNUP)

    assert events == ["get", "add", "commit", "rollback"]
