from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(kw_only=True, eq=False)
class PetPhoto:
    pet_id: UUID
    url: str
    cloudinary_public_id: str
    is_primary: bool = False
    id: UUID = field(init=False, repr=False)
    created_at: datetime = field(init=False, repr=False)
