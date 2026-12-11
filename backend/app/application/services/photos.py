import logging
from uuid import UUID, uuid4

from app.application.exceptions import (
    PetNotFoundError,
    PhotoNotFoundError,
    PhotoStorageError,
    PhotoTooLargeError,
    UnsupportedPhotoTypeError,
)
from app.application.ports import (
    PetRepository,
    PhotoRepository,
    PhotoStorage,
    StoredPhoto,
    UnitOfWork,
)
from app.domain.entities.pet import MAX_PHOTOS, Pet
from app.domain.entities.photo import PetPhoto
from app.domain.exceptions import PhotoLimitReachedError

logger = logging.getLogger(__name__)

MAX_PHOTO_BYTES = 5 * 1024 * 1024
MAX_URL_LENGTH = 500
MAX_PUBLIC_ID_LENGTH = 255


def detect_photo_type(content: bytes) -> str | None:
    if content.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "webp"
    return None


def validate_photo(content: bytes) -> None:
    if len(content) > MAX_PHOTO_BYTES:
        raise PhotoTooLargeError
    if detect_photo_type(content) is None:
        raise UnsupportedPhotoTypeError


class PhotoService:
    def __init__(
        self,
        pets: PetRepository,
        photos: PhotoRepository,
        storage: PhotoStorage,
        uow: UnitOfWork,
    ) -> None:
        self.pets = pets
        self.photos = photos
        self.storage = storage
        self.uow = uow

    def upload(self, shelter_id: UUID, pet_id: UUID, content: bytes) -> PetPhoto:
        try:
            pet = self._editable_pet(shelter_id, pet_id, lock=False)
            validate_photo(content)
            if len(pet.photos) >= MAX_PHOTOS:
                raise PhotoLimitReachedError
        finally:
            self.uow.rollback()

        stored = self.storage.upload(content, f"pets/{pet_id}/{uuid4().hex}")
        try:
            _check_stored(stored)
            pet = self._editable_pet(shelter_id, pet_id, lock=True)
            photo = PetPhoto(
                pet_id=pet.id, url=stored.url, cloudinary_public_id=stored.public_id
            )
            pet.add_photo(photo)
            self.uow.commit()
        except Exception:
            try:
                self.uow.rollback()
            finally:
                self._discard(pet_id, stored.public_id)
            raise
        return photo

    def set_primary(self, shelter_id: UUID, pet_id: UUID, photo_id: UUID) -> PetPhoto:
        try:
            pet, photo = self._locked_photo(shelter_id, pet_id, photo_id)
            if not photo.is_primary:
                pet.demote_primary_photo()
                self.photos.flush()
                pet.promote_photo(photo)
            self.uow.commit()
        except Exception:
            self.uow.rollback()
            raise
        return photo

    def delete(self, shelter_id: UUID, pet_id: UUID, photo_id: UUID) -> None:
        try:
            pet, photo = self._locked_photo(shelter_id, pet_id, photo_id)
            public_id = photo.cloudinary_public_id
            pet.remove_photo(photo)
            self.photos.flush()
            pet.promote_earliest_photo()
            self.uow.commit()
        except Exception:
            self.uow.rollback()
            raise
        self._discard(pet_id, public_id)

    def _editable_pet(self, shelter_id: UUID, pet_id: UUID, *, lock: bool) -> Pet:
        pet = self.pets.get_for_shelter(shelter_id, pet_id, lock=lock)
        if pet is None:
            raise PetNotFoundError
        pet.ensure_photos_editable()
        return pet

    def _locked_photo(
        self, shelter_id: UUID, pet_id: UUID, photo_id: UUID
    ) -> tuple[Pet, PetPhoto]:
        pet = self._editable_pet(shelter_id, pet_id, lock=True)
        photo = pet.find_photo(photo_id)
        if photo is None:
            raise PhotoNotFoundError
        return pet, photo

    def _discard(self, pet_id: UUID, public_id: str) -> None:
        try:
            self.storage.delete(public_id)
        except Exception:
            logger.warning(
                "Orphaned photo left in storage: pet_id=%s public_id=%s",
                pet_id,
                public_id,
                exc_info=True,
            )


def _check_stored(stored: StoredPhoto) -> None:
    if (
        not stored.url.startswith("https://")
        or len(stored.url) > MAX_URL_LENGTH
        or len(stored.public_id) > MAX_PUBLIC_ID_LENGTH
    ):
        raise PhotoStorageError
