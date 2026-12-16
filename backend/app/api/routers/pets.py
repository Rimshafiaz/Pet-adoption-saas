import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.dependencies import (
    CurrentAdopter,
    CurrentShelter,
    PetServiceDep,
    UserServiceDep,
)
from app.application.schemas.pet import (
    PetCreate,
    PetDetail,
    PetListParams,
    PetListResponse,
    PetRead,
    PetUpdate,
    PublicPetDetail,
    ShelterPetListParams,
)
from app.domain.entities.pet import Pet

router = APIRouter(tags=["pets"])


@router.get("/pets", response_model=PetListResponse)
def list_pets(
    params: Annotated[PetListParams, Query()], service: PetServiceDep
) -> PetListResponse:
    items, total = service.list_public(params)
    return PetListResponse(
        items=items, total=total, limit=params.limit, offset=params.offset
    )


@router.get("/pets/{pet_id}", response_model=PublicPetDetail)
def read_pet(
    pet_id: uuid.UUID, service: PetServiceDep, users: UserServiceDep
) -> PublicPetDetail:
    pet = service.get_public(pet_id)
    detail = PetDetail.model_validate(pet).model_dump()
    detail["shelter"] = users.get_public_shelter(pet.shelter_id)
    return PublicPetDetail.model_validate(detail)


@router.post("/pets", response_model=PetRead, status_code=status.HTTP_201_CREATED)
def create_pet(
    payload: PetCreate, shelter: CurrentShelter, service: PetServiceDep
) -> Pet:
    return service.create(shelter.id, payload)


@router.patch("/pets/{pet_id}", response_model=PetRead)
def update_pet(
    pet_id: uuid.UUID,
    payload: PetUpdate,
    shelter: CurrentShelter,
    service: PetServiceDep,
) -> Pet:
    return service.update(shelter.id, pet_id, payload)


@router.post("/pets/{pet_id}/archive", response_model=PetRead)
def archive_pet(
    pet_id: uuid.UUID, shelter: CurrentShelter, service: PetServiceDep
) -> Pet:
    return service.archive(shelter.id, pet_id)


@router.get("/shelter/pets", response_model=PetListResponse)
def list_own_pets(
    params: Annotated[ShelterPetListParams, Query()],
    shelter: CurrentShelter,
    service: PetServiceDep,
) -> PetListResponse:
    items, total = service.list_for_shelter(shelter.id, params)
    return PetListResponse(
        items=items, total=total, limit=params.limit, offset=params.offset
    )


@router.get("/shelter/pets/{pet_id}", response_model=PetDetail)
def read_own_pet(
    pet_id: uuid.UUID, shelter: CurrentShelter, service: PetServiceDep
) -> Pet:
    return service.get_for_shelter(shelter.id, pet_id, with_health=True)


@router.get("/me/adopted-pets", response_model=list[PetRead])
def list_adopted_pets(adopter: CurrentAdopter, service: PetServiceDep) -> list[Pet]:
    return service.list_adopted_by(adopter.id)
