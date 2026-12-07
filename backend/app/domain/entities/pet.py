from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID

from app.domain.entities.changes import check_editable_fields
from app.domain.entities.health import HealthCheckup, Vaccination
from app.domain.enums.pets import PetSex, PetSize, PetStatus, SpayNeuterStatus, Species
from app.domain.exceptions import (
    PetHealthLockedError,
    PetNotArchivableError,
    PetNotAvailableError,
    PetNotEditableError,
    PetNotReservedError,
)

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

    @property
    def is_editable(self) -> bool:
        return self.status in EDITABLE_STATUSES

    def update_details(self, changes: Mapping[str, object]) -> None:
        if not self.is_editable:
            raise PetNotEditableError
        check_editable_fields("Pet", changes, EDITABLE_FIELDS)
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
