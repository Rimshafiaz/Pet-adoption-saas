from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from app.domain.entities.changes import check_editable_fields
from app.domain.exceptions import InvalidHealthRecordError

VACCINATION_FIELDS = frozenset(
    {"vaccine_name", "administered_on", "next_due_on", "administered_by"}
)
CHECKUP_FIELDS = frozenset(
    {"checkup_date", "vet_name", "weight_kg", "vet_notes", "next_checkup_date"}
)


@dataclass(kw_only=True, eq=False)
class Vaccination:
    pet_id: UUID
    vaccine_name: str
    administered_on: date
    next_due_on: date | None = None
    administered_by: str | None = None
    id: UUID = field(init=False, repr=False)
    created_at: datetime = field(init=False, repr=False)

    def __post_init__(self) -> None:
        if self.next_due_on is not None and self.next_due_on < self.administered_on:
            raise InvalidHealthRecordError(
                "next_due_on", "next_due_on cannot be before administered_on"
            )

    def change(self, changes: Mapping[str, Any]) -> None:
        check_editable_fields("Vaccination", changes, VACCINATION_FIELDS)
        replace(self, **changes)
        for name, value in changes.items():
            setattr(self, name, value)


@dataclass(kw_only=True, eq=False)
class HealthCheckup:
    pet_id: UUID
    checkup_date: date
    vet_name: str | None = None
    weight_kg: Decimal | None = None
    vet_notes: str | None = None
    next_checkup_date: date | None = None
    id: UUID = field(init=False, repr=False)
    created_at: datetime = field(init=False, repr=False)

    def __post_init__(self) -> None:
        if (
            self.next_checkup_date is not None
            and self.next_checkup_date < self.checkup_date
        ):
            raise InvalidHealthRecordError(
                "next_checkup_date", "next_checkup_date cannot be before checkup_date"
            )

    def change(self, changes: Mapping[str, Any]) -> None:
        check_editable_fields("Health checkup", changes, CHECKUP_FIELDS)
        replace(self, **changes)
        for name, value in changes.items():
            setattr(self, name, value)
