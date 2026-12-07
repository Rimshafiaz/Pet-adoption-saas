from typing import Protocol
from uuid import UUID

from app.application.schemas.pet import PetListParams, ShelterPetListParams
from app.domain.entities.health import HealthCheckup, Vaccination
from app.domain.entities.pet import Pet
from app.domain.entities.user import User


class UnitOfWork(Protocol):
    def commit(self) -> None: ...

    def rollback(self) -> None: ...


class UserRepository(Protocol):
    def get(self, user_id: UUID) -> User | None: ...

    def add(self, user: User) -> None: ...


class PetRepository(Protocol):
    def add(self, pet: Pet) -> None: ...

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


class HealthRecordRepository(Protocol):
    def add(self, record: Vaccination | HealthCheckup) -> None: ...

    def get_vaccination(
        self, pet_id: UUID, vaccination_id: UUID
    ) -> Vaccination | None: ...

    def get_checkup(self, pet_id: UUID, checkup_id: UUID) -> HealthCheckup | None: ...

    def delete(self, record: Vaccination | HealthCheckup) -> None: ...
