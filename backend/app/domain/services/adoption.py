from collections.abc import Sequence

from app.domain.entities.adoption_application import AdoptionApplication
from app.domain.entities.pet import Pet
from app.domain.enums.pets import PetStatus
from app.domain.exceptions import (
    InvalidApplicationTransitionError,
    PetNotArchivableError,
    PetNotAvailableError,
    PetNotReservedError,
)

ADOPTION_COMPLETED = "The adoption has already been completed"


def approve(
    application: AdoptionApplication, pet: Pet, shelter_notes: str | None = None
) -> None:
    _ensure_belongs(application, pet)
    if not application.is_pending:
        raise InvalidApplicationTransitionError(
            "Only pending applications can be approved"
        )
    if pet.status != PetStatus.AVAILABLE:
        raise PetNotAvailableError
    application.approve(shelter_notes)
    pet.reserve()


def reject(
    application: AdoptionApplication, pet: Pet, shelter_notes: str | None = None
) -> None:
    releases_pet = _ensure_can_close(
        application, pet, "Only pending or approved applications can be rejected"
    )
    application.reject(shelter_notes)
    if releases_pet:
        pet.release_reservation()


def withdraw(application: AdoptionApplication, pet: Pet) -> None:
    releases_pet = _ensure_can_close(
        application, pet, "Only pending or approved applications can be withdrawn"
    )
    application.withdraw()
    if releases_pet:
        pet.release_reservation()


def complete_adoption(
    pet: Pet,
    approved: AdoptionApplication | None,
    pending: Sequence[AdoptionApplication],
) -> None:
    if pet.status != PetStatus.RESERVED:
        raise PetNotReservedError
    if approved is None or not approved.is_approved:
        raise InvalidApplicationTransitionError("This pet has no approved application")
    _ensure_belongs(approved, pet)
    _ensure_all_pending(pending, pet)
    pet.complete_adoption(approved.applicant_id)
    for application in pending:
        application.reject()


def archive(pet: Pet, pending: Sequence[AdoptionApplication]) -> None:
    if pet.status != PetStatus.AVAILABLE:
        raise PetNotArchivableError
    _ensure_all_pending(pending, pet)
    pet.archive()
    for application in pending:
        application.reject()


def _ensure_can_close(
    application: AdoptionApplication, pet: Pet, not_open_message: str
) -> bool:
    _ensure_belongs(application, pet)
    if not application.is_open:
        raise InvalidApplicationTransitionError(not_open_message)
    if application.is_approved and pet.status != PetStatus.RESERVED:
        raise InvalidApplicationTransitionError(ADOPTION_COMPLETED)
    return application.is_approved


def _ensure_belongs(application: AdoptionApplication, pet: Pet) -> None:
    if application.pet_id != pet.id:
        raise ValueError("Application does not belong to this pet")


def _ensure_all_pending(applications: Sequence[AdoptionApplication], pet: Pet) -> None:
    for application in applications:
        _ensure_belongs(application, pet)
        if not application.is_pending:
            raise ValueError("Only pending applications can be closed in bulk")
