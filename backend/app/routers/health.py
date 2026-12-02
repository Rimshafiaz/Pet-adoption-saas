import uuid
from collections.abc import Callable
from typing import NoReturn

from fastapi import APIRouter, HTTPException, Response, status

from app.core.auth import CurrentShelter
from app.core.database import DbSession
from app.models import HealthCheckup, Vaccination
from app.schemas.health import (
    CheckupCreate,
    CheckupRead,
    CheckupUpdate,
    VaccinationCreate,
    VaccinationRead,
    VaccinationUpdate,
)
from app.services import health as service
from app.services.pets import PetNotFoundError

router = APIRouter(tags=["health records"])


def _raise_http(error: Exception) -> NoReturn:
    if isinstance(error, PetNotFoundError):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pet not found")
    if isinstance(error, service.HealthRecordNotFoundError):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Health record not found")
    if isinstance(error, service.PetHealthLockedError):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Health records of adopted or archived pets cannot be changed",
        )
    if isinstance(error, service.InvalidHealthRecordError):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            [
                {
                    "type": "value_error",
                    "loc": ["body", error.field],
                    "msg": error.message,
                }
            ],
        )
    raise error


def _run[T](action: Callable[[], T]) -> T:
    try:
        return action()
    except (
        PetNotFoundError,
        service.HealthRecordNotFoundError,
        service.PetHealthLockedError,
        service.InvalidHealthRecordError,
    ) as error:
        _raise_http(error)


@router.post(
    "/pets/{pet_id}/vaccinations",
    response_model=VaccinationRead,
    status_code=status.HTTP_201_CREATED,
)
def add_vaccination(
    pet_id: uuid.UUID,
    payload: VaccinationCreate,
    shelter: CurrentShelter,
    db: DbSession,
) -> Vaccination:
    return _run(lambda: service.add_vaccination(db, shelter.id, pet_id, payload))


@router.patch(
    "/pets/{pet_id}/vaccinations/{vaccination_id}", response_model=VaccinationRead
)
def update_vaccination(
    pet_id: uuid.UUID,
    vaccination_id: uuid.UUID,
    payload: VaccinationUpdate,
    shelter: CurrentShelter,
    db: DbSession,
) -> Vaccination:
    return _run(
        lambda: service.update_vaccination(
            db, shelter.id, pet_id, vaccination_id, payload
        )
    )


@router.delete(
    "/pets/{pet_id}/vaccinations/{vaccination_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_vaccination(
    pet_id: uuid.UUID, vaccination_id: uuid.UUID, shelter: CurrentShelter, db: DbSession
) -> Response:
    _run(lambda: service.delete_vaccination(db, shelter.id, pet_id, vaccination_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/pets/{pet_id}/checkups",
    response_model=CheckupRead,
    status_code=status.HTTP_201_CREATED,
)
def add_checkup(
    pet_id: uuid.UUID, payload: CheckupCreate, shelter: CurrentShelter, db: DbSession
) -> HealthCheckup:
    return _run(lambda: service.add_checkup(db, shelter.id, pet_id, payload))


@router.patch("/pets/{pet_id}/checkups/{checkup_id}", response_model=CheckupRead)
def update_checkup(
    pet_id: uuid.UUID,
    checkup_id: uuid.UUID,
    payload: CheckupUpdate,
    shelter: CurrentShelter,
    db: DbSession,
) -> HealthCheckup:
    return _run(
        lambda: service.update_checkup(db, shelter.id, pet_id, checkup_id, payload)
    )


@router.delete(
    "/pets/{pet_id}/checkups/{checkup_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_checkup(
    pet_id: uuid.UUID, checkup_id: uuid.UUID, shelter: CurrentShelter, db: DbSession
) -> Response:
    _run(lambda: service.delete_checkup(db, shelter.id, pet_id, checkup_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
