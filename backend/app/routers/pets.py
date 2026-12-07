import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.database import DbSession
from app.dependencies import CurrentShelter
from app.domain.entities.pet import Pet
from app.schemas.pet import (
    PetCreate,
    PetDetail,
    PetListParams,
    PetListResponse,
    PetRead,
    PetUpdate,
    ShelterPetListParams,
)
from app.services import pets as service

router = APIRouter(tags=["pets"])


@router.get("/pets", response_model=PetListResponse)
def list_pets(
    params: Annotated[PetListParams, Query()], db: DbSession
) -> PetListResponse:
    items, total = service.list_public_pets(db, params)
    return PetListResponse(
        items=items, total=total, limit=params.limit, offset=params.offset
    )


@router.get("/pets/{pet_id}", response_model=PetDetail)
def read_pet(pet_id: uuid.UUID, db: DbSession) -> Pet:
    return service.get_public_pet(db, pet_id)


@router.post("/pets", response_model=PetRead, status_code=status.HTTP_201_CREATED)
def create_pet(payload: PetCreate, shelter: CurrentShelter, db: DbSession) -> Pet:
    return service.create_pet(db, shelter.id, payload)


@router.patch("/pets/{pet_id}", response_model=PetRead)
def update_pet(
    pet_id: uuid.UUID, payload: PetUpdate, shelter: CurrentShelter, db: DbSession
) -> Pet:
    return service.update_pet(db, shelter.id, pet_id, payload)


@router.post("/pets/{pet_id}/archive", response_model=PetRead)
def archive_pet(pet_id: uuid.UUID, shelter: CurrentShelter, db: DbSession) -> Pet:
    return service.archive_pet(db, shelter.id, pet_id)


@router.get("/shelter/pets", response_model=PetListResponse)
def list_own_pets(
    params: Annotated[ShelterPetListParams, Query()],
    shelter: CurrentShelter,
    db: DbSession,
) -> PetListResponse:
    items, total = service.list_shelter_pets(db, shelter.id, params)
    return PetListResponse(
        items=items, total=total, limit=params.limit, offset=params.offset
    )


@router.get("/shelter/pets/{pet_id}", response_model=PetDetail)
def read_own_pet(pet_id: uuid.UUID, shelter: CurrentShelter, db: DbSession) -> Pet:
    return service.get_shelter_pet(db, shelter.id, pet_id, with_health=True)
