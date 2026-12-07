import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.dependencies import AdoptionServiceDep, CurrentAdopter, CurrentShelter
from app.application.schemas.adoption_application import (
    AdoptionApplicationCreate,
    AdoptionApplicationRead,
    ShelterAdoptionApplicationList,
    ShelterAdoptionApplicationRead,
    ShelterApplicationListParams,
    ShelterDecision,
)
from app.application.schemas.pet import PetRead
from app.domain.entities.adoption_application import AdoptionApplication
from app.domain.entities.pet import Pet

router = APIRouter(tags=["adoption applications"])


@router.post(
    "/pets/{pet_id}/applications",
    response_model=AdoptionApplicationRead,
    status_code=status.HTTP_201_CREATED,
)
def submit_application(
    pet_id: uuid.UUID,
    payload: AdoptionApplicationCreate,
    adopter: CurrentAdopter,
    service: AdoptionServiceDep,
) -> AdoptionApplication:
    return service.submit(adopter.id, pet_id, payload)


@router.get("/me/applications", response_model=list[AdoptionApplicationRead])
def list_my_applications(
    adopter: CurrentAdopter, service: AdoptionServiceDep
) -> list[AdoptionApplication]:
    return service.list_for_applicant(adopter.id)


@router.post(
    "/applications/{application_id}/withdraw", response_model=AdoptionApplicationRead
)
def withdraw_application(
    application_id: uuid.UUID, adopter: CurrentAdopter, service: AdoptionServiceDep
) -> AdoptionApplication:
    return service.withdraw(adopter.id, application_id)


@router.get("/shelter/applications", response_model=ShelterAdoptionApplicationList)
def list_shelter_applications(
    params: Annotated[ShelterApplicationListParams, Query()],
    shelter: CurrentShelter,
    service: AdoptionServiceDep,
) -> ShelterAdoptionApplicationList:
    items, total = service.list_for_shelter(shelter.id, params)
    return ShelterAdoptionApplicationList.model_validate(
        {
            "items": items,
            "total": total,
            "limit": params.limit,
            "offset": params.offset,
        },
        from_attributes=True,
    )


@router.post(
    "/applications/{application_id}/approve",
    response_model=ShelterAdoptionApplicationRead,
)
def approve_application(
    application_id: uuid.UUID,
    shelter: CurrentShelter,
    service: AdoptionServiceDep,
    payload: ShelterDecision | None = None,
) -> AdoptionApplication:
    notes = payload.shelter_notes if payload else None
    return service.approve(shelter.id, application_id, notes)


@router.post(
    "/applications/{application_id}/reject",
    response_model=ShelterAdoptionApplicationRead,
)
def reject_application(
    application_id: uuid.UUID,
    shelter: CurrentShelter,
    service: AdoptionServiceDep,
    payload: ShelterDecision | None = None,
) -> AdoptionApplication:
    notes = payload.shelter_notes if payload else None
    return service.reject(shelter.id, application_id, notes)


@router.post("/pets/{pet_id}/mark-adopted", response_model=PetRead)
def mark_adopted(
    pet_id: uuid.UUID, shelter: CurrentShelter, service: AdoptionServiceDep
) -> Pet:
    return service.complete_adoption(shelter.id, pet_id)
