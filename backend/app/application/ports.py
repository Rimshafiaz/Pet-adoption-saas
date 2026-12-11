from collections.abc import Collection
from dataclasses import dataclass
from datetime import date
from typing import Protocol
from uuid import UUID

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
from app.domain.enums.pets import PetStatus


@dataclass(frozen=True)
class StoredPhoto:
    url: str
    public_id: str


class PhotoStorage(Protocol):
    def upload(self, content: bytes, key: str) -> StoredPhoto: ...

    def delete(self, public_id: str) -> None: ...


class UnitOfWork(Protocol):
    def commit(self) -> None: ...

    def rollback(self) -> None: ...


class UserRepository(Protocol):
    def get(self, user_id: UUID) -> User | None: ...

    def add(self, user: User) -> None: ...


class PetRepository(Protocol):
    def add(self, pet: Pet) -> None: ...

    def get(self, pet_id: UUID, *, lock: bool = False) -> Pet | None: ...

    def list_adopted_by(self, adopter_id: UUID) -> list[Pet]: ...

    def list_public(self, params: PetListParams) -> tuple[list[Pet], int]: ...

    def get_public(self, pet_id: UUID) -> Pet | None: ...

    def list_for_shelter(
        self, shelter_id: UUID, params: ShelterPetListParams
    ) -> tuple[list[Pet], int]: ...

    def get_for_shelter(
        self,
        shelter_id: UUID,
        pet_id: UUID,
        *,
        lock: bool = False,
        with_health: bool = False,
    ) -> Pet | None: ...


class PhotoRepository(Protocol):
    def flush(self) -> None: ...


class FavouriteRepository(Protocol):
    def add(self, user_id: UUID, pet_id: UUID) -> None: ...

    def remove(self, user_id: UUID, pet_id: UUID) -> None: ...

    def list_pets(self, user_id: UUID) -> list[Pet]: ...


class HealthRecordRepository(Protocol):
    def add(self, record: Vaccination | HealthCheckup) -> None: ...

    def get_vaccination(
        self, pet_id: UUID, vaccination_id: UUID
    ) -> Vaccination | None: ...

    def get_checkup(self, pet_id: UUID, checkup_id: UUID) -> HealthCheckup | None: ...

    def delete(self, record: Vaccination | HealthCheckup) -> None: ...


class AdoptionApplicationRepository(Protocol):
    def add(self, application: AdoptionApplication) -> None: ...

    def flush(self) -> None: ...

    def pet_id_of(
        self, application_id: UUID, *, applicant_id: UUID | None = None
    ) -> UUID | None: ...

    def get(
        self, application_id: UUID, *, lock: bool = False
    ) -> AdoptionApplication | None: ...

    def get_approved_for_pet(
        self, pet_id: UUID, *, lock: bool = False
    ) -> AdoptionApplication | None: ...

    def list_pending_for_pet(
        self, pet_id: UUID, *, lock: bool = False
    ) -> list[AdoptionApplication]: ...

    def list_for_applicant(self, applicant_id: UUID) -> list[AdoptionApplication]: ...

    def list_for_shelter(
        self, shelter_id: UUID, params: ShelterApplicationListParams
    ) -> tuple[list[AdoptionApplication], int]: ...


class ShelterDashboardRepository(Protocol):
    def pet_counts(self, shelter_id: UUID) -> PetStatusCounts: ...

    def application_counts(self, shelter_id: UUID) -> ApplicationStatusCounts: ...

    def upcoming_checkups(
        self,
        shelter_id: UUID,
        *,
        pet_statuses: Collection[PetStatus],
        as_of: date,
        due_by: date,
        limit: int,
    ) -> list[UpcomingCheckup]: ...

    def overdue_vaccinations(
        self,
        shelter_id: UUID,
        *,
        pet_statuses: Collection[PetStatus],
        as_of: date,
        limit: int,
    ) -> list[OverdueVaccination]: ...
