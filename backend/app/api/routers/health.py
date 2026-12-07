import uuid

from fastapi import APIRouter, Response, status

from app.api.dependencies import CurrentShelter, HealthRecordServiceDep
from app.application.schemas.health import (
    CheckupCreate,
    CheckupRead,
    CheckupUpdate,
    VaccinationCreate,
    VaccinationRead,
    VaccinationUpdate,
)
from app.domain.entities.health import HealthCheckup, Vaccination

router = APIRouter(tags=["health records"])


@router.post(
    "/pets/{pet_id}/vaccinations",
    response_model=VaccinationRead,
    status_code=status.HTTP_201_CREATED,
)
def add_vaccination(
    pet_id: uuid.UUID,
    payload: VaccinationCreate,
    shelter: CurrentShelter,
    service: HealthRecordServiceDep,
) -> Vaccination:
    return service.add_vaccination(shelter.id, pet_id, payload)


@router.patch(
    "/pets/{pet_id}/vaccinations/{vaccination_id}", response_model=VaccinationRead
)
def update_vaccination(
    pet_id: uuid.UUID,
    vaccination_id: uuid.UUID,
    payload: VaccinationUpdate,
    shelter: CurrentShelter,
    service: HealthRecordServiceDep,
) -> Vaccination:
    return service.update_vaccination(shelter.id, pet_id, vaccination_id, payload)


@router.delete(
    "/pets/{pet_id}/vaccinations/{vaccination_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_vaccination(
    pet_id: uuid.UUID,
    vaccination_id: uuid.UUID,
    shelter: CurrentShelter,
    service: HealthRecordServiceDep,
) -> Response:
    service.delete_vaccination(shelter.id, pet_id, vaccination_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/pets/{pet_id}/checkups",
    response_model=CheckupRead,
    status_code=status.HTTP_201_CREATED,
)
def add_checkup(
    pet_id: uuid.UUID,
    payload: CheckupCreate,
    shelter: CurrentShelter,
    service: HealthRecordServiceDep,
) -> HealthCheckup:
    return service.add_checkup(shelter.id, pet_id, payload)


@router.patch("/pets/{pet_id}/checkups/{checkup_id}", response_model=CheckupRead)
def update_checkup(
    pet_id: uuid.UUID,
    checkup_id: uuid.UUID,
    payload: CheckupUpdate,
    shelter: CurrentShelter,
    service: HealthRecordServiceDep,
) -> HealthCheckup:
    return service.update_checkup(shelter.id, pet_id, checkup_id, payload)


@router.delete(
    "/pets/{pet_id}/checkups/{checkup_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_checkup(
    pet_id: uuid.UUID,
    checkup_id: uuid.UUID,
    shelter: CurrentShelter,
    service: HealthRecordServiceDep,
) -> Response:
    service.delete_checkup(shelter.id, pet_id, checkup_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
