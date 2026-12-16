import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.application.schemas.pet import Pagination
from app.application.schemas.user import City, Phone
from app.domain.enums.applications import ApplicationStatus, HousingType
from app.domain.enums.pets import PetStatus, Species


class AdoptionApplicationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    housing_type: HousingType
    has_garden: bool | None = None
    other_pets: str | None = Field(default=None, max_length=2000)
    experience: str | None = Field(default=None, max_length=2000)
    message: str | None = Field(default=None, max_length=2000)
    city: City | None = None
    contact_phone: Phone | None = None


class ShelterDecision(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    shelter_notes: str | None = Field(default=None, max_length=2000)


class ApplicationPetSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    species: Species
    status: PetStatus


class ApplicantSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    display_name: str
    email: str


class AdoptionApplicationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    pet: ApplicationPetSummary
    status: ApplicationStatus
    housing_type: HousingType
    has_garden: bool | None
    other_pets: str | None
    experience: str | None
    message: str | None
    city: str | None
    contact_phone: str | None
    decided_at: datetime | None
    created_at: datetime


class ShelterAdoptionApplicationRead(AdoptionApplicationRead):
    applicant: ApplicantSummary
    shelter_notes: str | None


class ShelterApplicationListParams(Pagination):
    status: ApplicationStatus | None = None
    pet_id: uuid.UUID | None = None


class ShelterAdoptionApplicationList(BaseModel):
    items: list[ShelterAdoptionApplicationRead]
    total: int
    limit: int
    offset: int
