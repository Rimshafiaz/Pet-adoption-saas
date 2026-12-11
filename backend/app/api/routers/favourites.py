import uuid

from fastapi import APIRouter, Response, status

from app.api.dependencies import CurrentAdopter, FavouriteServiceDep
from app.application.schemas.pet import PetRead
from app.domain.entities.pet import Pet

router = APIRouter(tags=["favourites"])


@router.put("/pets/{pet_id}/favourite", status_code=status.HTTP_204_NO_CONTENT)
def add_favourite(
    pet_id: uuid.UUID, adopter: CurrentAdopter, service: FavouriteServiceDep
) -> Response:
    service.add(adopter.id, pet_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/pets/{pet_id}/favourite", status_code=status.HTTP_204_NO_CONTENT)
def remove_favourite(
    pet_id: uuid.UUID, adopter: CurrentAdopter, service: FavouriteServiceDep
) -> Response:
    service.remove(adopter.id, pet_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me/favourites", response_model=list[PetRead])
def list_favourites(adopter: CurrentAdopter, service: FavouriteServiceDep) -> list[Pet]:
    return service.list_pets(adopter.id)
