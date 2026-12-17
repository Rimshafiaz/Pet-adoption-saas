from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID

from app.domain.entities.changes import check_editable_fields
from app.domain.entities.health import HealthCheckup, Vaccination
from app.domain.entities.photo import PetPhoto
from app.domain.enums.pets import (
    BirdType,
    PetSex,
    PetSize,
    PetStatus,
    SpayNeuterStatus,
    Species,
)
from app.domain.exceptions import (
    PetHealthLockedError,
    PetNotArchivableError,
    PetNotAvailableError,
    PetNotEditableError,
    PetNotReservedError,
    PetPhotosLockedError,
    PhotoLimitReachedError,
    UnlistableAnimalError,
)

MAX_PHOTOS = 10

LISTABLE_SPECIES = frozenset({Species.DOG, Species.CAT, Species.RABBIT, Species.BIRD})

EDITABLE_STATUSES = frozenset({PetStatus.AVAILABLE, PetStatus.RESERVED})
EDITABLE_FIELDS = frozenset(
    {
        "name",
        "species",
        "breed",
        "sex",
        "age_months",
        "size",
        "description",
        "temperament",
        "spay_neuter_status",
        "medical_conditions",
    }
)


@dataclass(kw_only=True, eq=False)
class Pet:
    shelter_id: UUID
    name: str
    species: Species
    sex: PetSex
    size: PetSize
    breed: str | None = None
    age_months: int | None = None
    description: str | None = None
    temperament: str | None = None
    spay_neuter_status: SpayNeuterStatus = SpayNeuterStatus.UNKNOWN
    medical_conditions: str | None = None
    status: PetStatus = PetStatus.AVAILABLE
    adopter_id: UUID | None = None
    adopted_at: datetime | None = None
    id: UUID = field(init=False, repr=False)
    created_at: datetime = field(init=False, repr=False)
    updated_at: datetime = field(init=False, repr=False)
    vaccinations: list[Vaccination] = field(default_factory=list, repr=False)
    health_checkups: list[HealthCheckup] = field(default_factory=list, repr=False)
    photos: list[PetPhoto] = field(default_factory=list, repr=False)

    def __post_init__(self) -> None:
        self.breed = listable_breed(self.species, self.breed)

    @property
    def is_editable(self) -> bool:
        return self.status in EDITABLE_STATUSES

    def update_details(self, changes: Mapping[str, object]) -> None:
        if not self.is_editable:
            raise PetNotEditableError
        check_editable_fields("Pet", changes, EDITABLE_FIELDS)
        if "species" in changes or "breed" in changes:
            species = changes.get("species", self.species)
            breed = changes.get("breed", self.breed)
            if not isinstance(species, Species) or not (
                breed is None or isinstance(breed, str)
            ):
                raise TypeError("species and breed must be a Species and a string")
            changes = {**changes, "breed": listable_breed(species, breed)}
        for name, value in changes.items():
            setattr(self, name, value)

    def archive(self) -> None:
        if self.status != PetStatus.AVAILABLE:
            raise PetNotArchivableError
        self.status = PetStatus.ARCHIVED

    def ensure_health_records_editable(self) -> None:
        if not self.is_editable:
            raise PetHealthLockedError

    def ensure_accepting_applications(self) -> None:
        if self.status != PetStatus.AVAILABLE:
            raise PetNotAvailableError

    def reserve(self) -> None:
        self.ensure_accepting_applications()
        self.status = PetStatus.RESERVED

    def release_reservation(self) -> None:
        if self.status != PetStatus.RESERVED:
            raise PetNotReservedError
        self.status = PetStatus.AVAILABLE

    def complete_adoption(self, adopter_id: UUID) -> None:
        if self.status != PetStatus.RESERVED:
            raise PetNotReservedError
        self.status = PetStatus.ADOPTED
        self.adopter_id = adopter_id
        self.adopted_at = datetime.now(UTC)

    @property
    def primary_photo(self) -> PetPhoto | None:
        return next((photo for photo in self.photos if photo.is_primary), None)

    @property
    def primary_photo_url(self) -> str | None:
        primary = self.primary_photo
        return primary.url if primary is not None else None

    def find_photo(self, photo_id: UUID) -> PetPhoto | None:
        return next((photo for photo in self.photos if photo.id == photo_id), None)

    def add_photo(self, photo: PetPhoto) -> None:
        self.ensure_photos_editable()
        if "id" in vars(photo):
            raise ValueError("Only new photos can be added")
        if photo.pet_id != self.id:
            raise ValueError("Photo does not belong to this pet")
        if any(existing is photo for existing in self.photos):
            raise ValueError("Photo is already attached to this pet")
        if len(self.photos) >= MAX_PHOTOS:
            raise PhotoLimitReachedError
        photo.is_primary = self.primary_photo is None
        self.photos.append(photo)

    def remove_photo(self, photo: PetPhoto) -> None:
        self.ensure_photos_editable()
        self._ensure_attached(photo)
        self.photos.remove(photo)

    def demote_primary_photo(self) -> PetPhoto | None:
        self.ensure_photos_editable()
        primary = self.primary_photo
        if primary is not None:
            primary.is_primary = False
        return primary

    def promote_photo(self, photo: PetPhoto) -> None:
        self.ensure_photos_editable()
        self._ensure_attached(photo)
        primary = self.primary_photo
        if primary is not None and primary is not photo:
            raise ValueError("Demote the current primary photo first")
        photo.is_primary = True

    def promote_earliest_photo(self) -> PetPhoto | None:
        self.ensure_photos_editable()
        if not self.photos or self.primary_photo is not None:
            return None
        earliest = min(self.photos, key=lambda photo: (photo.created_at, photo.id))
        earliest.is_primary = True
        return earliest

    def ensure_photos_editable(self) -> None:
        if not self.is_editable:
            raise PetPhotosLockedError

    def _ensure_attached(self, photo: PetPhoto) -> None:
        if not any(existing is photo for existing in self.photos):
            raise ValueError("Photo does not belong to this pet")


def listable_breed(species: Species, breed: str | None) -> str | None:
    if species not in LISTABLE_SPECIES:
        raise UnlistableAnimalError(
            "species", "Shelters can only list dogs, cats, rabbits and birds"
        )
    if species != Species.BIRD:
        return breed
    match = next(
        (
            bird
            for bird in BirdType
            if breed is not None and bird.casefold() == breed.strip().casefold()
        ),
        None,
    )
    if match is None:
        raise UnlistableAnimalError(
            "breed", "Birds must be a budgie, cockatiel, lovebird or finch"
        )
    return match.value
