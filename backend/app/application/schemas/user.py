import uuid
from datetime import datetime
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.domain.enums.users import UserRole


class ShelterProfileIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    city: str = Field(min_length=1, max_length=80)
    phone: str | None = Field(default=None, max_length=30)
    description: str | None = Field(default=None, max_length=2000)


class OnboardingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    display_name: str = Field(min_length=1, max_length=120)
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
    phone: str | None
    description: str | None


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    display_name: str
    role: UserRole
    created_at: datetime
    shelter: ShelterRead | None
