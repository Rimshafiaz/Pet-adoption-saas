from uuid import UUID

from app.application.exceptions import (
    AdoptionApplicationNotFoundError,
    PetNotFoundError,
)
from app.application.ports import (
    AdoptionApplicationRepository,
    PetRepository,
    UnitOfWork,
)
from app.application.schemas.adoption_application import (
    AdoptionApplicationCreate,
    ShelterApplicationListParams,
)
from app.domain.entities.adoption_application import AdoptionApplication
from app.domain.entities.pet import Pet
from app.domain.enums.pets import PetStatus
from app.domain.services import adoption


class AdoptionService:
    def __init__(
        self,
        pets: PetRepository,
        applications: AdoptionApplicationRepository,
        uow: UnitOfWork,
    ) -> None:
        self.pets = pets
        self.applications = applications
        self.uow = uow

    def submit(
        self, adopter_id: UUID, pet_id: UUID, data: AdoptionApplicationCreate
    ) -> AdoptionApplication:
        try:
            pet = self.pets.get(pet_id, lock=True)
            if pet is None or pet.status == PetStatus.ARCHIVED:
                raise PetNotFoundError
            pet.ensure_accepting_applications()
            application = AdoptionApplication(
                pet_id=pet.id, applicant_id=adopter_id, **data.model_dump()
            )
            self.applications.add(application)
            self.uow.commit()
        except Exception:
            self.uow.rollback()
            raise
        return application

    def list_for_applicant(self, adopter_id: UUID) -> list[AdoptionApplication]:
        return self.applications.list_for_applicant(adopter_id)

    def list_for_shelter(
        self, shelter_id: UUID, params: ShelterApplicationListParams
    ) -> tuple[list[AdoptionApplication], int]:
        return self.applications.list_for_shelter(shelter_id, params)

    def approve(
        self, shelter_id: UUID, application_id: UUID, shelter_notes: str | None
    ) -> AdoptionApplication:
        try:
            application, pet = self._lock_for_shelter(shelter_id, application_id)
            adoption.approve(application, pet, shelter_notes)
            self.applications.flush()
            self.uow.commit()
        except Exception:
            self.uow.rollback()
            raise
        return application

    def reject(
        self, shelter_id: UUID, application_id: UUID, shelter_notes: str | None
    ) -> AdoptionApplication:
        try:
            application, pet = self._lock_for_shelter(shelter_id, application_id)
            adoption.reject(application, pet, shelter_notes)
            self.uow.commit()
        except Exception:
            self.uow.rollback()
            raise
        return application

    def withdraw(self, adopter_id: UUID, application_id: UUID) -> AdoptionApplication:
        try:
            pet_id = self.applications.pet_id_of(
                application_id, applicant_id=adopter_id
            )
            pet = self.pets.get(pet_id, lock=True) if pet_id is not None else None
            application, pet = self._lock_application(application_id, pet)
            adoption.withdraw(application, pet)
            self.uow.commit()
        except Exception:
            self.uow.rollback()
            raise
        return application

    def complete_adoption(self, shelter_id: UUID, pet_id: UUID) -> Pet:
        try:
            pet = self.pets.get_for_shelter(shelter_id, pet_id, lock=True)
            if pet is None:
                raise PetNotFoundError
            approved = self.applications.get_approved_for_pet(pet.id, lock=True)
            pending = self.applications.list_pending_for_pet(pet.id, lock=True)
            adoption.complete_adoption(pet, approved, pending)
            self.uow.commit()
        except Exception:
            self.uow.rollback()
            raise
        return pet

    def _lock_for_shelter(
        self, shelter_id: UUID, application_id: UUID
    ) -> tuple[AdoptionApplication, Pet]:
        pet_id = self.applications.pet_id_of(application_id)
        pet = (
            self.pets.get_for_shelter(shelter_id, pet_id, lock=True)
            if pet_id is not None
            else None
        )
        return self._lock_application(application_id, pet)

    def _lock_application(
        self, application_id: UUID, pet: Pet | None
    ) -> tuple[AdoptionApplication, Pet]:
        if pet is None:
            raise AdoptionApplicationNotFoundError
        application = self.applications.get(application_id, lock=True)
        if application is None:
            raise AdoptionApplicationNotFoundError
        return application, pet
