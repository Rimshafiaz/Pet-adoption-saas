import uuid

import pytest

from app.application.exceptions import (
    AdoptionApplicationNotFoundError,
    DuplicateAdoptionApplicationError,
    PetNotFoundError,
)
from app.application.schemas.adoption_application import AdoptionApplicationCreate
from app.application.services.adoption import AdoptionService
from app.application.services.pets import PetService
from app.domain.entities.adoption_application import AdoptionApplication
from app.domain.enums.applications import ApplicationStatus, HousingType
from app.domain.enums.pets import PetStatus
from app.domain.exceptions import (
    InvalidApplicationTransitionError,
    PetNotAvailableError,
)
from tests.test_application_services import (
    SHELTER,
    FakeUnitOfWork,
    InMemoryAdoptionApplicationRepository,
    InMemoryPetRepository,
    stored_pet,
)

FORM = AdoptionApplicationCreate(housing_type="house", has_garden=True)


def stored_application(pet, status=ApplicationStatus.PENDING, applicant_id=None):
    application = AdoptionApplication(
        pet_id=pet.id,
        applicant_id=applicant_id or uuid.uuid4(),
        housing_type=HousingType.APARTMENT,
        status=status,
    )
    application.id = uuid.uuid4()
    return application


def service_for(pet, *applications, uow=None, **repository_options):
    pets = InMemoryPetRepository(pet)
    store = InMemoryAdoptionApplicationRepository(*applications, **repository_options)
    uow = uow or FakeUnitOfWork()
    return AdoptionService(pets, store, uow), pets, store, uow


def test_submit_locks_the_pet_adds_a_pending_application_and_commits():
    pet = stored_pet()
    adopter_id = uuid.uuid4()
    service, pets, store, uow = service_for(pet)

    application = service.submit(adopter_id, pet.id, FORM)

    assert store.added == [application]
    assert (application.pet_id, application.applicant_id) == (pet.id, adopter_id)
    assert application.status == ApplicationStatus.PENDING
    assert pets.lock_requests == [pet.id]
    assert (uow.commits, uow.rollbacks) == (1, 0)


@pytest.mark.parametrize(
    ("status", "error"),
    [
        (PetStatus.RESERVED, PetNotAvailableError),
        (PetStatus.ADOPTED, PetNotAvailableError),
        (PetStatus.ARCHIVED, PetNotFoundError),
    ],
)
def test_submit_to_unavailable_pet_rolls_back(status, error):
    pet = stored_pet(status)
    service, _, store, uow = service_for(pet)

    with pytest.raises(error):
        service.submit(uuid.uuid4(), pet.id, FORM)

    assert store.added == []
    assert (uow.commits, uow.rollbacks) == (0, 1)


def test_duplicate_pending_application_rolls_back():
    pet = stored_pet()
    service, _, _, uow = service_for(pet, add_error=DuplicateAdoptionApplicationError())

    with pytest.raises(DuplicateAdoptionApplicationError):
        service.submit(uuid.uuid4(), pet.id, FORM)

    assert (uow.commits, uow.rollbacks) == (0, 1)


def test_approve_reserves_the_pet_flushes_and_commits():
    pet = stored_pet()
    application = stored_application(pet)
    service, pets, store, uow = service_for(pet, application)

    service.approve(SHELTER, application.id, "Lovely family")

    assert application.status == ApplicationStatus.APPROVED
    assert application.shelter_notes == "Lovely family"
    assert pet.status == PetStatus.RESERVED
    assert pets.lock_requests == [pet.id]
    assert store.flushes == 1
    assert (uow.commits, uow.rollbacks) == (1, 0)


def test_another_shelter_cannot_decide_and_never_locks_the_pet():
    pet = stored_pet()
    application = stored_application(pet)
    service, pets, _, uow = service_for(pet, application)

    with pytest.raises(AdoptionApplicationNotFoundError):
        service.approve(uuid.uuid4(), application.id, None)

    assert pets.lock_requests == []
    assert application.status == ApplicationStatus.PENDING
    assert (uow.commits, uow.rollbacks) == (0, 1)


def test_unknown_application_is_not_found():
    pet = stored_pet()
    service, _, _, uow = service_for(pet)

    with pytest.raises(AdoptionApplicationNotFoundError):
        service.reject(SHELTER, uuid.uuid4(), None)

    assert uow.rollbacks == 1


def test_second_approval_for_a_reserved_pet_is_refused_without_changes():
    pet = stored_pet()
    first, second = stored_application(pet), stored_application(pet)
    service, _, _, uow = service_for(pet, first, second)

    service.approve(SHELTER, first.id, None)
    with pytest.raises(PetNotAvailableError):
        service.approve(SHELTER, second.id, None)

    assert (first.status, second.status) == (
        ApplicationStatus.APPROVED,
        ApplicationStatus.PENDING,
    )
    assert (uow.commits, uow.rollbacks) == (1, 1)


def test_approved_index_violation_at_flush_rolls_back():
    pet = stored_pet()
    application = stored_application(pet)
    service, _, _, uow = service_for(
        pet,
        application,
        flush_error=InvalidApplicationTransitionError(
            "This pet already has an approved application"
        ),
    )

    with pytest.raises(InvalidApplicationTransitionError):
        service.approve(SHELTER, application.id, None)

    assert (uow.commits, uow.rollbacks) == (0, 1)


def test_revoking_an_approval_releases_the_pet():
    pet = stored_pet(PetStatus.RESERVED)
    application = stored_application(pet, ApplicationStatus.APPROVED)
    service, _, _, uow = service_for(pet, application)

    service.reject(SHELTER, application.id, "Applicant stopped responding")

    assert application.status == ApplicationStatus.REJECTED
    assert pet.status == PetStatus.AVAILABLE
    assert (uow.commits, uow.rollbacks) == (1, 0)


def test_applicant_withdraws_an_approval_and_releases_the_pet():
    pet = stored_pet(PetStatus.RESERVED)
    applicant_id = uuid.uuid4()
    application = stored_application(pet, ApplicationStatus.APPROVED, applicant_id)
    service, _, _, uow = service_for(pet, application)

    service.withdraw(applicant_id, application.id)

    assert application.status == ApplicationStatus.WITHDRAWN
    assert pet.status == PetStatus.AVAILABLE
    assert (uow.commits, uow.rollbacks) == (1, 0)


def test_another_adopter_cannot_withdraw_and_never_locks_the_pet():
    pet = stored_pet()
    application = stored_application(pet)
    service, pets, _, uow = service_for(pet, application)

    with pytest.raises(AdoptionApplicationNotFoundError):
        service.withdraw(uuid.uuid4(), application.id)

    assert pets.lock_requests == []
    assert application.status == ApplicationStatus.PENDING
    assert uow.rollbacks == 1


def test_complete_adoption_rejects_remaining_pending_and_commits():
    pet = stored_pet(PetStatus.RESERVED)
    approved = stored_application(pet, ApplicationStatus.APPROVED)
    others = [stored_application(pet), stored_application(pet)]
    service, _, _, uow = service_for(pet, approved, *others)

    service.complete_adoption(SHELTER, pet.id)

    assert (pet.status, pet.adopter_id) == (PetStatus.ADOPTED, approved.applicant_id)
    assert {a.status for a in others} == {ApplicationStatus.REJECTED}
    assert (uow.commits, uow.rollbacks) == (1, 0)


def test_failed_completion_commit_rolls_back():
    pet = stored_pet(PetStatus.RESERVED)
    approved = stored_application(pet, ApplicationStatus.APPROVED)
    uow = FakeUnitOfWork(commit_error=RuntimeError("connection lost"))
    service, _, _, _ = service_for(pet, approved, uow=uow)

    with pytest.raises(RuntimeError):
        service.complete_adoption(SHELTER, pet.id)

    assert (uow.commits, uow.rollbacks) == (1, 1)


def test_complete_adoption_of_another_shelters_pet_is_not_found():
    pet = stored_pet(PetStatus.RESERVED)
    service, _, _, uow = service_for(pet)

    with pytest.raises(PetNotFoundError):
        service.complete_adoption(uuid.uuid4(), pet.id)

    assert uow.rollbacks == 1


def test_archiving_rejects_pending_applications_in_the_same_transaction():
    pet = stored_pet()
    pending = [stored_application(pet), stored_application(pet)]
    store = InMemoryAdoptionApplicationRepository(*pending)
    uow = FakeUnitOfWork()

    PetService(InMemoryPetRepository(pet), store, uow).archive(SHELTER, pet.id)

    assert pet.status == PetStatus.ARCHIVED
    assert {a.status for a in pending} == {ApplicationStatus.REJECTED}
    assert (uow.commits, uow.rollbacks) == (1, 0)
