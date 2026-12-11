from uuid import UUID

from app.application.exceptions import PetNotFoundError
from app.application.ports import FavouriteRepository, PetRepository, UnitOfWork
from app.domain.entities.pet import Pet
from app.domain.enums.pets import PetStatus


class FavouriteService:
    def __init__(
        self, pets: PetRepository, favourites: FavouriteRepository, uow: UnitOfWork
    ) -> None:
        self.pets = pets
        self.favourites = favourites
        self.uow = uow

    def add(self, user_id: UUID, pet_id: UUID) -> None:
        try:
            self._ensure_visible(pet_id)
            self.favourites.add(user_id, pet_id)
            self.uow.commit()
        except Exception:
            self.uow.rollback()
            raise

    def remove(self, user_id: UUID, pet_id: UUID) -> None:
        try:
            self._ensure_visible(pet_id)
            self.favourites.remove(user_id, pet_id)
            self.uow.commit()
        except Exception:
            self.uow.rollback()
            raise

    def list_pets(self, user_id: UUID) -> list[Pet]:
        return self.favourites.list_pets(user_id)

    def _ensure_visible(self, pet_id: UUID) -> None:
        pet = self.pets.get(pet_id)
        if pet is None or pet.status is PetStatus.ARCHIVED:
            raise PetNotFoundError
