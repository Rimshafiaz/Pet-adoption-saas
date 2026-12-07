import uuid
from datetime import date
from uuid import UUID

import pytest

from app.application.exceptions import HealthRecordNotFoundError, PetNotFoundError
from app.application.schemas.health import VaccinationCreate, VaccinationUpdate
from app.application.schemas.pet import (
    PetCreate,
    PetListParams,
    PetUpdate,
    ShelterPetListParams,
)
from app.application.services.health import HealthRecordService
from app.application.services.pets import PetService
from app.domain.entities.health import HealthCheckup, Vaccination
from app.domain.entities.pet import Pet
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
        if lock:
            self.lock_requests.append(pet_id)
        pet = self.pets.get(pet_id)
        return pet if pet and pet.shelter_id == shelter_id else None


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

    PetService(pets, uow).update(SHELTER, pet.id, PetUpdate(name="Max"))

    assert pet.name == "Max"
    assert pets.lock_requests == [pet.id]
    assert (uow.commits, uow.rollbacks) == (1, 0)


def test_update_of_adopted_pet_rolls_back_without_committing():
    pet = stored_pet(PetStatus.ADOPTED)
    uow = FakeUnitOfWork()

    with pytest.raises(PetNotEditableError):
        PetService(InMemoryPetRepository(pet), uow).update(
            SHELTER, pet.id, PetUpdate(name="Max")
        )

    assert pet.name == "Biscuit"
    assert (uow.commits, uow.rollbacks) == (0, 1)


def test_archive_of_reserved_pet_rolls_back_without_committing():
    pet = stored_pet(PetStatus.RESERVED)
    uow = FakeUnitOfWork()

    with pytest.raises(PetNotArchivableError):
        PetService(InMemoryPetRepository(pet), uow).archive(SHELTER, pet.id)

    assert pet.status == PetStatus.RESERVED
    assert (uow.commits, uow.rollbacks) == (0, 1)


def test_another_shelters_pet_is_not_found_and_rolled_back():
    pet = stored_pet()
    uow = FakeUnitOfWork()

    with pytest.raises(PetNotFoundError):
        PetService(InMemoryPetRepository(pet), uow).archive(uuid.uuid4(), pet.id)

    assert pet.status == PetStatus.AVAILABLE
    assert (uow.commits, uow.rollbacks) == (0, 1)


def test_commit_failure_rolls_back_and_propagates_the_original_error():
    pet = stored_pet()
    failure = RuntimeError("connection lost during commit")
    uow = FakeUnitOfWork(commit_error=failure)

    with pytest.raises(RuntimeError) as raised:
        PetService(InMemoryPetRepository(pet), uow).archive(SHELTER, pet.id)

    assert raised.value is failure
    assert (uow.commits, uow.rollbacks) == (1, 1)


def test_unexpected_repository_error_rolls_back():
    uow = FakeUnitOfWork()
    pets = InMemoryPetRepository(error=ConnectionError("database unavailable"))

    with pytest.raises(ConnectionError):
        PetService(pets, uow).update(SHELTER, uuid.uuid4(), PetUpdate(name="Max"))

    assert (uow.commits, uow.rollbacks) == (0, 1)


def test_create_adds_the_pet_and_commits():
    pets, uow = InMemoryPetRepository(), FakeUnitOfWork()

    pet = PetService(pets, uow).create(
        SHELTER, PetCreate(name="Bella", species="cat", sex="female", size="small")
    )

    assert pets.added == [pet]
    assert pet.shelter_id == SHELTER
    assert pet.status == PetStatus.AVAILABLE
    assert (uow.commits, uow.rollbacks) == (1, 0)


def test_failed_create_commit_rolls_back():
    uow = FakeUnitOfWork(commit_error=RuntimeError("unique violation"))

    with pytest.raises(RuntimeError):
        PetService(InMemoryPetRepository(), uow).create(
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
