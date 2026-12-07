import uuid

import pytest

from app.domain.entities.adoption_application import AdoptionApplication
from app.domain.entities.pet import Pet
from app.domain.enums.applications import ApplicationStatus, HousingType
from app.domain.enums.pets import PetSex, PetSize, PetStatus, Species
from app.domain.exceptions import (
    InvalidApplicationTransitionError,
    PetNotArchivableError,
    PetNotAvailableError,
    PetNotReservedError,
)
from app.domain.services import adoption

PENDING = ApplicationStatus.PENDING
APPROVED = ApplicationStatus.APPROVED
REJECTED = ApplicationStatus.REJECTED
WITHDRAWN = ApplicationStatus.WITHDRAWN


def make_pet(status: PetStatus = PetStatus.AVAILABLE) -> Pet:
    pet = Pet(
        shelter_id=uuid.uuid4(),
        name="Biscuit",
        species=Species.DOG,
        sex=PetSex.MALE,
        size=PetSize.MEDIUM,
        status=status,
    )
    pet.id = uuid.uuid4()
    return pet


def make_application(
    pet: Pet, status: ApplicationStatus = PENDING
) -> AdoptionApplication:
    application = AdoptionApplication(
        pet_id=pet.id,
        applicant_id=uuid.uuid4(),
        housing_type=HousingType.HOUSE,
        status=status,
    )
    application.id = uuid.uuid4()
    return application


def snapshot(*entities) -> list[tuple]:
    return [
        (e.status, getattr(e, "decided_at", None), getattr(e, "adopter_id", None))
        for e in entities
    ]


def test_new_application_is_pending_without_a_decision():
    application = make_application(make_pet())

    assert application.status == PENDING
    assert application.decided_at is None
    assert application.shelter_notes is None


def test_pet_transitions_keep_adoption_fields_consistent():
    pet = make_pet()
    adopter_id = uuid.uuid4()

    pet.reserve()
    assert (pet.status, pet.adopter_id, pet.adopted_at) == (
        PetStatus.RESERVED,
        None,
        None,
    )
    pet.release_reservation()
    assert pet.status == PetStatus.AVAILABLE
    pet.reserve()
    pet.complete_adoption(adopter_id)
    assert (pet.status, pet.adopter_id) == (PetStatus.ADOPTED, adopter_id)
    assert pet.adopted_at is not None


@pytest.mark.parametrize(
    "status", [PetStatus.RESERVED, PetStatus.ADOPTED, PetStatus.ARCHIVED]
)
def test_only_available_pets_accept_applications(status):
    with pytest.raises(PetNotAvailableError):
        make_pet(status).ensure_accepting_applications()


def test_approve_reserves_the_pet_and_records_the_decision():
    pet = make_pet()
    application = make_application(pet)

    adoption.approve(application, pet, "Home visit went well")

    assert application.status == APPROVED
    assert application.decided_at is not None
    assert application.shelter_notes == "Home visit went well"
    assert pet.status == PetStatus.RESERVED


@pytest.mark.parametrize("status", [APPROVED, REJECTED, WITHDRAWN])
def test_only_pending_applications_can_be_approved(status):
    pet = make_pet()
    application = make_application(pet, status)
    before = snapshot(application, pet)

    with pytest.raises(
        InvalidApplicationTransitionError, match="Only pending applications"
    ):
        adoption.approve(application, pet)

    assert snapshot(application, pet) == before


@pytest.mark.parametrize(
    "status", [PetStatus.RESERVED, PetStatus.ADOPTED, PetStatus.ARCHIVED]
)
def test_approval_requires_an_available_pet_and_changes_nothing_otherwise(status):
    pet = make_pet(status)
    application = make_application(pet)
    before = snapshot(application, pet)

    with pytest.raises(PetNotAvailableError):
        adoption.approve(application, pet)

    assert snapshot(application, pet) == before


def test_rejecting_a_pending_application_leaves_the_pet_untouched():
    pet = make_pet()
    application = make_application(pet)

    adoption.reject(application, pet)

    assert application.status == REJECTED
    assert application.decided_at is not None
    assert pet.status == PetStatus.AVAILABLE


@pytest.mark.parametrize("close", [adoption.reject, adoption.withdraw])
def test_closing_an_approved_application_releases_the_reservation(close):
    pet = make_pet()
    application = make_application(pet)
    adoption.approve(application, pet)

    close(application, pet)

    assert application.status in {REJECTED, WITHDRAWN}
    assert pet.status == PetStatus.AVAILABLE


@pytest.mark.parametrize("close", [adoption.reject, adoption.withdraw])
def test_approved_application_cannot_be_closed_after_adoption(close):
    pet = make_pet(PetStatus.ADOPTED)
    application = make_application(pet, APPROVED)
    before = snapshot(application, pet)

    with pytest.raises(
        InvalidApplicationTransitionError, match="already been completed"
    ):
        close(application, pet)

    assert snapshot(application, pet) == before


@pytest.mark.parametrize("close", [adoption.reject, adoption.withdraw])
@pytest.mark.parametrize("status", [REJECTED, WITHDRAWN])
def test_terminal_applications_cannot_be_closed_again(close, status):
    pet = make_pet()
    application = make_application(pet, status)

    with pytest.raises(InvalidApplicationTransitionError):
        close(application, pet)

    assert application.status == status


def test_withdrawing_a_pending_application_keeps_the_pet_available():
    pet = make_pet()
    application = make_application(pet)

    adoption.withdraw(application, pet)

    assert (application.status, pet.status) == (WITHDRAWN, PetStatus.AVAILABLE)


def test_completion_adopts_the_pet_and_rejects_remaining_pending_applications():
    pet = make_pet()
    approved = make_application(pet)
    adoption.approve(approved, pet)
    pending = [make_application(pet), make_application(pet)]

    adoption.complete_adoption(pet, approved, pending)

    assert pet.status == PetStatus.ADOPTED
    assert pet.adopter_id == approved.applicant_id
    assert approved.status == APPROVED
    assert {a.status for a in pending} == {REJECTED}
    assert all(a.decided_at is not None for a in pending)


def test_completion_requires_a_reserved_pet():
    pet = make_pet()
    approved = make_application(pet, APPROVED)

    with pytest.raises(PetNotReservedError):
        adoption.complete_adoption(pet, approved, [])

    assert pet.status == PetStatus.AVAILABLE


def test_completion_requires_an_approved_application():
    pet = make_pet(PetStatus.RESERVED)

    with pytest.raises(InvalidApplicationTransitionError, match="no approved"):
        adoption.complete_adoption(pet, None, [])

    assert pet.status == PetStatus.RESERVED


def test_completion_rejects_an_approved_application_of_another_pet():
    pet = make_pet(PetStatus.RESERVED)
    foreign = make_application(make_pet(), APPROVED)

    with pytest.raises(ValueError, match="does not belong"):
        adoption.complete_adoption(pet, foreign, [])

    assert (pet.status, pet.adopter_id) == (PetStatus.RESERVED, None)


def test_completion_checks_every_pending_application_before_changing_anything():
    pet = make_pet(PetStatus.RESERVED)
    approved = make_application(pet, APPROVED)
    mine = make_application(pet)
    foreign = make_application(make_pet())

    with pytest.raises(ValueError):
        adoption.complete_adoption(pet, approved, [mine, foreign])

    assert pet.status == PetStatus.RESERVED
    assert mine.status == PENDING


@pytest.mark.parametrize(
    "action", [adoption.approve, adoption.reject, adoption.withdraw]
)
def test_application_must_belong_to_the_supplied_pet(action):
    pet = make_pet()
    foreign = make_application(make_pet())

    with pytest.raises(ValueError, match="does not belong"):
        action(foreign, pet)

    assert (foreign.status, pet.status) == (PENDING, PetStatus.AVAILABLE)


def test_archiving_rejects_pending_applications():
    pet = make_pet()
    pending = [make_application(pet), make_application(pet)]

    adoption.archive(pet, pending)

    assert pet.status == PetStatus.ARCHIVED
    assert {a.status for a in pending} == {REJECTED}


@pytest.mark.parametrize(
    "status", [PetStatus.RESERVED, PetStatus.ADOPTED, PetStatus.ARCHIVED]
)
def test_archiving_is_refused_unless_available_and_changes_nothing(status):
    pet = make_pet(status)
    pending = [make_application(pet)]

    with pytest.raises(PetNotArchivableError):
        adoption.archive(pet, pending)

    assert pet.status == status
    assert pending[0].status == PENDING
