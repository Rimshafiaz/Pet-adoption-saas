import uuid
from datetime import date, datetime
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator

from app.application.schemas.health import CheckupRead, VaccinationRead
from app.application.schemas.photo import PhotoRead
from app.application.schemas.user import PublicShelterRead
from app.domain.enums.pets import PetSex, PetSize, PetStatus, SpayNeuterStatus, Species

MAX_AGE_MONTHS = 600


class PetCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=80)
    species: Species
    breed: str | None = Field(default=None, max_length=80)
    sex: PetSex
    age_months: int | None = Field(default=None, ge=0, le=MAX_AGE_MONTHS)
    size: PetSize
    description: str | None = Field(default=None, max_length=5000)
    temperament: str | None = Field(default=None, max_length=2000)
    spay_neuter_status: SpayNeuterStatus = SpayNeuterStatus.UNKNOWN
    medical_conditions: str | None = Field(default=None, max_length=5000)


class PetUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(default=None, min_length=1, max_length=80)
    species: Species = None
    breed: str | None = Field(default=None, max_length=80)
    sex: PetSex = None
    age_months: int | None = Field(default=None, ge=0, le=MAX_AGE_MONTHS)
    size: PetSize = None
    description: str | None = Field(default=None, max_length=5000)
    temperament: str | None = Field(default=None, max_length=2000)
    spay_neuter_status: SpayNeuterStatus = None
    medical_conditions: str | None = Field(default=None, max_length=5000)


class PetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    shelter_id: uuid.UUID
    name: str
    species: Species
    breed: str | None
    sex: PetSex
    age_months: int | None
    size: PetSize
    description: str | None
    temperament: str | None
    spay_neuter_status: SpayNeuterStatus
    medical_conditions: str | None
    status: PetStatus
    primary_photo_url: str | None
    created_at: datetime
    updated_at: datetime


class PetDetail(PetRead):
    photos: list[PhotoRead]
    vaccinations: list[VaccinationRead]
    health_checkups: list[CheckupRead]

    @computed_field
    @property
    def last_checkup_date(self) -> date | None:
        latest = self._latest_checkup()
        return latest.checkup_date if latest else None

    @computed_field
    @property
    def next_checkup_date(self) -> date | None:
        latest = self._latest_checkup()
        return latest.next_checkup_date if latest else None

    def _latest_checkup(self) -> CheckupRead | None:
        return max(
            self.health_checkups,
            key=lambda checkup: (checkup.checkup_date, checkup.created_at),
            default=None,
        )


class PublicPetDetail(PetDetail):
    shelter: PublicShelterRead


class Pagination(BaseModel):
    limit: int = Field(default=20, ge=1, le=50)
    offset: int = Field(default=0, ge=0)


class PetListParams(Pagination):
    species: Species | None = None
    size: PetSize | None = None
    sex: PetSex | None = None
    min_age_months: int | None = Field(default=None, ge=0, le=MAX_AGE_MONTHS)
    max_age_months: int | None = Field(default=None, ge=0, le=MAX_AGE_MONTHS)
    status: Literal[PetStatus.AVAILABLE, PetStatus.RESERVED, PetStatus.ADOPTED] = (
        PetStatus.AVAILABLE
    )

    @model_validator(mode="after")
    def age_range_is_ordered(self) -> Self:
        if (
            self.min_age_months is not None
            and self.max_age_months is not None
            and self.min_age_months > self.max_age_months
        ):
            raise ValueError("min_age_months must not exceed max_age_months")
        return self


class ShelterPetListParams(Pagination):
    status: PetStatus | None = None


class PetListResponse(BaseModel):
    items: list[PetRead]
    total: int
    limit: int
    offset: int
