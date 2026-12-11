import uuid

import pytest

from app.application.exceptions import PetNotFoundError
from app.application.services.favourites import FavouriteService
from app.domain.enums.pets import PetStatus
from tests.test_application_services import (
    FakeUnitOfWork,
    InMemoryPetRepository,
    stored_pet,
)

ADOPTER = uuid.uuid4()


class FakeFavourites:
    def __init__(self, error: Exception | None = None) -> None:
        self.calls: list[tuple[str, uuid.UUID, uuid.UUID]] = []
        self.listed = [stored_pet()]
        self.error = error

    def add(self, user_id: uuid.UUID, pet_id: uuid.UUID) -> None:
        self.calls.append(("add", user_id, pet_id))
        if self.error is not None:
            raise self.error

    def remove(self, user_id: uuid.UUID, pet_id: uuid.UUID) -> None:
        self.calls.append(("remove", user_id, pet_id))
        if self.error is not None:
            raise self.error

    def list_pets(self, user_id: uuid.UUID) -> list:
        self.calls.append(("list", user_id, user_id))
        return self.listed


def service_for(*pets, favourites=None, uow=None):
    pet_repository = InMemoryPetRepository(*pets)
    favourites = favourites or FakeFavourites()
    uow = uow or FakeUnitOfWork()
    return (
        FavouriteService(pet_repository, favourites, uow),
        pet_repository,
        favourites,
        uow,
    )


@pytest.mark.parametrize("action", ["add", "remove"])
@pytest.mark.parametrize(
    "status", [PetStatus.AVAILABLE, PetStatus.RESERVED, PetStatus.ADOPTED]
)
def test_visible_pet_is_changed_and_committed_without_locking(action, status):
    pet = stored_pet(status)
    service, pets, favourites, uow = service_for(pet)

    getattr(service, action)(ADOPTER, pet.id)

    assert favourites.calls == [(action, ADOPTER, pet.id)]
    assert (uow.commits, uow.rollbacks) == (1, 0)
    assert pets.lock_requests == []


@pytest.mark.parametrize("action", ["add", "remove"])
def test_repeated_calls_each_commit_without_error(action):
    pet = stored_pet()
    service, _, favourites, uow = service_for(pet)

    getattr(service, action)(ADOPTER, pet.id)
    getattr(service, action)(ADOPTER, pet.id)

    assert favourites.calls == [(action, ADOPTER, pet.id)] * 2
    assert (uow.commits, uow.rollbacks) == (2, 0)


@pytest.mark.parametrize("action", ["add", "remove"])
@pytest.mark.parametrize("archived", [False, True], ids=["unknown", "archived"])
def test_unknown_or_archived_pet_is_not_found_and_nothing_changes(action, archived):
    pet = stored_pet(PetStatus.ARCHIVED)
    service, _, favourites, uow = service_for(pet)
    target = pet.id if archived else uuid.uuid4()

    with pytest.raises(PetNotFoundError):
        getattr(service, action)(ADOPTER, target)

    assert favourites.calls == []
    assert (uow.commits, uow.rollbacks) == (0, 1)


@pytest.mark.parametrize("action", ["add", "remove"])
def test_commit_failure_rolls_back_and_reraises(action):
    pet = stored_pet()
    failure = RuntimeError("database down")
    service, _, favourites, uow = service_for(
        pet, uow=FakeUnitOfWork(commit_error=failure)
    )

    with pytest.raises(RuntimeError) as raised:
        getattr(service, action)(ADOPTER, pet.id)

    assert raised.value is failure
    assert favourites.calls == [(action, ADOPTER, pet.id)]
    assert (uow.commits, uow.rollbacks) == (1, 1)


@pytest.mark.parametrize("action", ["add", "remove"])
def test_repository_failure_rolls_back_without_committing(action):
    pet = stored_pet()
    failure = RuntimeError("statement failed")
    service, _, _, uow = service_for(pet, favourites=FakeFavourites(error=failure))

    with pytest.raises(RuntimeError) as raised:
        getattr(service, action)(ADOPTER, pet.id)

    assert raised.value is failure
    assert (uow.commits, uow.rollbacks) == (0, 1)


def test_list_returns_the_repository_result_without_a_transaction():
    service, pets, favourites, uow = service_for()

    assert service.list_pets(ADOPTER) is favourites.listed
    assert favourites.calls == [("list", ADOPTER, ADOPTER)]
    assert (uow.commits, uow.rollbacks) == (0, 0)
    assert pets.lock_requests == []
