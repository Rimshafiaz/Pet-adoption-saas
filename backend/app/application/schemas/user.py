import uuid
from datetime import datetime
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.domain.enums.users import UserRole

PHONE_PATTERN = r"^\+?[0-9][0-9 -]{5,18}[0-9]$"
EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

Phone = Annotated[str, Field(min_length=7, max_length=20, pattern=PHONE_PATTERN)]
ContactEmail = Annotated[str, Field(max_length=254, pattern=EMAIL_PATTERN)]
City = Annotated[str, Field(min_length=1, max_length=80)]
StreetAddress = Annotated[str, Field(min_length=1, max_length=200)]
DisplayName = Annotated[str, Field(min_length=1, max_length=120)]


class ShelterProfileIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    city: City
    address: StreetAddress | None = None
    phone: Phone | None = None
    contact_email: ContactEmail | None = None
    description: str | None = Field(default=None, max_length=2000)


class ShelterProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    display_name: DisplayName
    city: City
    address: StreetAddress
    phone: Phone
    contact_email: ContactEmail
    description: str | None = Field(default=None, max_length=2000)


class OnboardingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    display_name: DisplayName
    role: Literal[UserRole.ADOPTER, UserRole.SHELTER]
    shelter: ShelterProfileIn | None = None

    @model_validator(mode="after")
    def shelter_profile_matches_role(self) -> Self:
        if self.role == UserRole.SHELTER and self.shelter is None:
            raise ValueError("Shelter details are required for shelter accounts")
        if self.role == UserRole.ADOPTER and self.shelter is not None:
            raise ValueError("Shelter details are only allowed for shelter accounts")
        return self


class ShelterRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    city: str
    address: str | None
    phone: str | None
    contact_email: str | None
    description: str | None


class PublicShelterRead(BaseModel):
    id: uuid.UUID
    name: str
    city: str
    address: str | None
    phone: str | None
    contact_email: str | None
    description: str | None


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    display_name: str
    role: UserRole
    created_at: datetime
    shelter: ShelterRead | None
