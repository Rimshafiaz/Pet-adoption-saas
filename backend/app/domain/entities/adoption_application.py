from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID

from app.domain.entities.pet import Pet
from app.domain.entities.user import User
from app.domain.enums.applications import ApplicationStatus, HousingType
from app.domain.exceptions import InvalidApplicationTransitionError

OPEN_STATUSES = frozenset({ApplicationStatus.PENDING, ApplicationStatus.APPROVED})


@dataclass(kw_only=True, eq=False)
class AdoptionApplication:
    pet_id: UUID
    applicant_id: UUID
    housing_type: HousingType
    has_garden: bool | None = None
    other_pets: str | None = None
    experience: str | None = None
    message: str | None = None
    city: str | None = None
    contact_phone: str | None = None
    shelter_notes: str | None = None
    status: ApplicationStatus = ApplicationStatus.PENDING
    decided_at: datetime | None = None
    id: UUID = field(init=False, repr=False)
    created_at: datetime = field(init=False, repr=False)
    pet: Pet = field(init=False, repr=False)
    applicant: User = field(init=False, repr=False)

    @property
    def is_pending(self) -> bool:
        return self.status == ApplicationStatus.PENDING

    @property
    def is_approved(self) -> bool:
        return self.status == ApplicationStatus.APPROVED

    @property
    def is_open(self) -> bool:
        return self.status in OPEN_STATUSES

    def approve(self, shelter_notes: str | None = None) -> None:
        if not self.is_pending:
            raise InvalidApplicationTransitionError(
                "Only pending applications can be approved"
            )
        self._decide(ApplicationStatus.APPROVED, shelter_notes)

    def reject(self, shelter_notes: str | None = None) -> None:
        if not self.is_open:
            raise InvalidApplicationTransitionError(
                "Only pending or approved applications can be rejected"
            )
        self._decide(ApplicationStatus.REJECTED, shelter_notes)

    def withdraw(self) -> None:
        if not self.is_open:
            raise InvalidApplicationTransitionError(
                "Only pending or approved applications can be withdrawn"
            )
        self._decide(ApplicationStatus.WITHDRAWN, None)

    def _decide(self, status: ApplicationStatus, shelter_notes: str | None) -> None:
        self.status = status
        self.decided_at = datetime.now(UTC)
        if shelter_notes is not None:
            self.shelter_notes = shelter_notes
