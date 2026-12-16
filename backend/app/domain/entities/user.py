from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from app.domain.enums.users import UserRole


@dataclass(kw_only=True, eq=False)
class Shelter:
    city: str
    phone: str | None = None
    description: str | None = None
    address: str | None = None
    contact_email: str | None = None
    user_id: UUID = field(init=False, repr=False)
    created_at: datetime = field(init=False, repr=False)


@dataclass(kw_only=True, eq=False)
class User:
    id: UUID
    email: str
    display_name: str
    role: UserRole
    shelter: Shelter | None = None
    created_at: datetime = field(init=False, repr=False)

    def __post_init__(self) -> None:
        if (self.role == UserRole.SHELTER) != (self.shelter is not None):
            raise ValueError(
                "A shelter profile is required for shelter accounts and "
                "not allowed for adopter accounts"
            )

    def update_shelter_profile(
        self,
        *,
        display_name: str,
        city: str,
        address: str,
        phone: str,
        contact_email: str,
        description: str | None,
    ) -> None:
        if self.shelter is None:
            raise ValueError("Only shelter accounts have a shelter profile")
        self.display_name = display_name
        self.shelter.city = city
        self.shelter.address = address
        self.shelter.phone = phone
        self.shelter.contact_email = contact_email
        self.shelter.description = description
