from uuid import UUID

from app.application.exceptions import PetNotFoundError
from app.application.ports import (
    AdoptionApplicationRepository,
    PetRepository,
    UnitOfWork,
)
from app.application.schemas.pet import (
    PetCreate,
    PetListParams,
    PetUpdate,
    ShelterPetListParams,
)
from app.domain.entities.pet import Pet
from app.domain.services import adoption


class PetService:
    def __init__(
        self,
        pets: PetRepository,
        applications: AdoptionApplicationRepository,
        uow: UnitOfWork,
    ) -> None:
        self.pets = pets
        self.applications = applications
        self.uow = uow

    def list_public(self, params: PetListParams) -> tuple[list[Pet], int]:
        return self.pets.list_public(params)

    def get_public(self, pet_id: UUID) -> Pet:
        pet = self.pets.get_public(pet_id)
        if pet is None:
            raise PetNotFoundError
        return pet

    def list_for_shelter(
        self, shelter_id: UUID, params: ShelterPetListParams
    ) -> tuple[list[Pet], int]:
        return self.pets.list_for_shelter(shelter_id, params)

    def get_for_shelter(
        self, shelter_id: UUID, pet_id: UUID, *, with_health: bool = False
    ) -> Pet:
        pet = self.pets.get_for_shelter(shelter_id, pet_id, with_health=with_health)
        if pet is None:
            raise PetNotFoundError
        return pet

    def list_adopted_by(self, adopter_id: UUID) -> list[Pet]:
        return self.pets.list_adopted_by(adopter_id)

    def create(self, shelter_id: UUID, data: PetCreate) -> Pet:
        pet = Pet(shelter_id=shelter_id, **data.model_dump())
        try:
            self.pets.add(pet)
            self.uow.commit()
        except Exception:
            self.uow.rollback()
            raise
        return pet

    def update(self, shelter_id: UUID, pet_id: UUID, data: PetUpdate) -> Pet:
        try:
            pet = self._lock(shelter_id, pet_id)
            pet.update_details(data.model_dump(exclude_unset=True))
            self.uow.commit()
        except Exception:
            self.uow.rollback()
            raise
        return pet

    def archive(self, shelter_id: UUID, pet_id: UUID) -> Pet:
        try:
            pet = self._lock(shelter_id, pet_id)
            pending = self.applications.list_pending_for_pet(pet.id, lock=True)
            adoption.archive(pet, pending)
            self.uow.commit()
        except Exception:
            self.uow.rollback()
            raise
        return pet

    def _lock(self, shelter_id: UUID, pet_id: UUID) -> Pet:
        pet = self.pets.get_for_shelter(shelter_id, pet_id, lock=True)
        if pet is None:
            raise PetNotFoundError
        return pet
