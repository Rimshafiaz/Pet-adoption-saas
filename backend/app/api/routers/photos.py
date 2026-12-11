import uuid
from typing import Annotated

from fastapi import APIRouter, File, Response, UploadFile, status

from app.api.dependencies import CurrentShelter, PhotoServiceDep
from app.application.schemas.photo import PhotoRead
from app.application.services.photos import MAX_PHOTO_BYTES
from app.domain.entities.photo import PetPhoto

router = APIRouter(tags=["pet photos"])


@router.post(
    "/pets/{pet_id}/photos",
    response_model=PhotoRead,
    status_code=status.HTTP_201_CREATED,
)
def upload_photo(
    pet_id: uuid.UUID,
    file: Annotated[UploadFile, File()],
    shelter: CurrentShelter,
    service: PhotoServiceDep,
) -> PetPhoto:
    content = file.file.read(MAX_PHOTO_BYTES + 1)
    return service.upload(shelter.id, pet_id, content)


@router.delete(
    "/pets/{pet_id}/photos/{photo_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_photo(
    pet_id: uuid.UUID,
    photo_id: uuid.UUID,
    shelter: CurrentShelter,
    service: PhotoServiceDep,
) -> Response:
    service.delete(shelter.id, pet_id, photo_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/pets/{pet_id}/photos/{photo_id}/primary", response_model=PhotoRead)
def set_primary_photo(
    pet_id: uuid.UUID,
    photo_id: uuid.UUID,
    shelter: CurrentShelter,
    service: PhotoServiceDep,
) -> PetPhoto:
    return service.set_primary(shelter.id, pet_id, photo_id)
