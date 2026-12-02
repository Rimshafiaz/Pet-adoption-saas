import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


def _not_in_future(value: date | None, field: str) -> None:
    if value is not None and value > date.today():
        raise ValueError(f"{field} cannot be in the future")


def _not_before(later: date | None, earlier: date | None, message: str) -> None:
    if later is not None and earlier is not None and later < earlier:
        raise ValueError(message)


class VaccinationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    vaccine_name: str = Field(min_length=1, max_length=120)
    administered_on: date
    next_due_on: date | None = None
    administered_by: str | None = Field(default=None, max_length=120)

    @model_validator(mode="after")
    def check_dates(self) -> Self:
        _not_in_future(self.administered_on, "administered_on")
        _not_before(
            self.next_due_on,
            self.administered_on,
            "next_due_on cannot be before administered_on",
        )
        return self


class VaccinationUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    vaccine_name: str = Field(default=None, min_length=1, max_length=120)
    administered_on: date = None
    next_due_on: date | None = None
    administered_by: str | None = Field(default=None, max_length=120)

    @model_validator(mode="after")
    def check_dates(self) -> Self:
        _not_in_future(self.administered_on, "administered_on")
        _not_before(
            self.next_due_on,
            self.administered_on,
            "next_due_on cannot be before administered_on",
        )
        return self


class VaccinationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    vaccine_name: str
    administered_on: date
    next_due_on: date | None
    administered_by: str | None
    created_at: datetime


class CheckupCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    checkup_date: date
    vet_name: str | None = Field(default=None, max_length=120)
    weight_kg: Decimal | None = Field(
        default=None, gt=0, max_digits=5, decimal_places=2
    )
    vet_notes: str | None = Field(default=None, max_length=5000)
    next_checkup_date: date | None = None

    @model_validator(mode="after")
    def check_dates(self) -> Self:
        _not_in_future(self.checkup_date, "checkup_date")
        _not_before(
            self.next_checkup_date,
            self.checkup_date,
            "next_checkup_date cannot be before checkup_date",
        )
        return self


class CheckupUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    checkup_date: date = None
    vet_name: str | None = Field(default=None, max_length=120)
    weight_kg: Decimal | None = Field(
        default=None, gt=0, max_digits=5, decimal_places=2
    )
    vet_notes: str | None = Field(default=None, max_length=5000)
    next_checkup_date: date | None = None

    @model_validator(mode="after")
    def check_dates(self) -> Self:
        _not_in_future(self.checkup_date, "checkup_date")
        _not_before(
            self.next_checkup_date,
            self.checkup_date,
            "next_checkup_date cannot be before checkup_date",
        )
        return self


class CheckupRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    checkup_date: date
    vet_name: str | None
    weight_kg: Decimal | None
    vet_notes: str | None
    next_checkup_date: date | None
    created_at: datetime
