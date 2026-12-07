from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from app.domain.enums.users import UserRole


@dataclass(kw_only=True, eq=False)
class Shelter:
    city: str
    phone: str | None = None
    description: str | None = None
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
