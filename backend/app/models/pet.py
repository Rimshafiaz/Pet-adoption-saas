import uuid
from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, enum_column_type

if TYPE_CHECKING:
    from app.models.health import HealthCheckup, Vaccination


class Species(StrEnum):
    DOG = "dog"
    CAT = "cat"
    RABBIT = "rabbit"
    BIRD = "bird"
    OTHER = "other"


class PetSex(StrEnum):
    MALE = "male"
    FEMALE = "female"
    UNKNOWN = "unknown"


class PetSize(StrEnum):
    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"
    UNKNOWN = "unknown"


class SpayNeuterStatus(StrEnum):
    YES = "yes"
    NO = "no"
    UNKNOWN = "unknown"


class PetStatus(StrEnum):
    AVAILABLE = "available"
    RESERVED = "reserved"
    ADOPTED = "adopted"
    ARCHIVED = "archived"


class Pet(Base):
    __tablename__ = "pets"
    __table_args__ = (
        CheckConstraint("age_months >= 0", name="age_months_non_negative"),
        CheckConstraint(
            "status = 'adopted' OR (adopter_id IS NULL AND adopted_at IS NULL)",
            name="adoption_fields_only_when_adopted",
        ),
        CheckConstraint(
            "status <> 'adopted' OR adopted_at IS NOT NULL",
            name="adopted_requires_adopted_at",
        ),
        Index("ix_pets_status_species", "status", "species"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    shelter_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("shelters.user_id", ondelete="RESTRICT"), index=True
    )
    name: Mapped[str] = mapped_column(String(80))
    species: Mapped[Species] = mapped_column(enum_column_type(Species, "species"))
    breed: Mapped[str | None] = mapped_column(String(80))
    sex: Mapped[PetSex] = mapped_column(enum_column_type(PetSex, "sex"))
    age_months: Mapped[int | None]
    size: Mapped[PetSize] = mapped_column(enum_column_type(PetSize, "size"))
    description: Mapped[str | None] = mapped_column(Text)
    temperament: Mapped[str | None] = mapped_column(Text)
    spay_neuter_status: Mapped[SpayNeuterStatus] = mapped_column(
        enum_column_type(SpayNeuterStatus, "spay_neuter_status"),
        server_default=SpayNeuterStatus.UNKNOWN.value,
    )
    medical_conditions: Mapped[str | None] = mapped_column(Text)
    status: Mapped[PetStatus] = mapped_column(
        enum_column_type(PetStatus, "pet_status"),
        server_default=PetStatus.AVAILABLE.value,
    )
    adopter_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    adopted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    photos: Mapped[list["PetPhoto"]] = relationship(
        back_populates="pet", cascade="all, delete-orphan", passive_deletes=True
    )
    vaccinations: Mapped[list["Vaccination"]] = relationship(
        back_populates="pet",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Vaccination.administered_on.desc()",
    )
    health_checkups: Mapped[list["HealthCheckup"]] = relationship(
        back_populates="pet",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="HealthCheckup.checkup_date.desc()",
    )


class PetPhoto(Base):
    __tablename__ = "pet_photos"
    __table_args__ = (
        Index(
            "uq_pet_photos_one_primary_per_pet",
            "pet_id",
            unique=True,
            postgresql_where=text("is_primary"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    pet_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("pets.id", ondelete="CASCADE"), index=True
    )
    url: Mapped[str] = mapped_column(String(500))
    cloudinary_public_id: Mapped[str] = mapped_column(String(255))
    is_primary: Mapped[bool] = mapped_column(server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    pet: Mapped[Pet] = relationship(back_populates="photos")
