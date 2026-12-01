import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, enum_column_type
from app.models.pet import Pet
from app.models.user import User


class ApplicationStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


class HousingType(StrEnum):
    HOUSE = "house"
    APARTMENT = "apartment"
    OTHER = "other"


class AdoptionApplication(Base):
    __tablename__ = "adoption_applications"
    __table_args__ = (
        CheckConstraint(
            "(status = 'pending') = (decided_at IS NULL)",
            name="decided_at_matches_status",
        ),
        Index(
            "uq_adoption_applications_one_pending_per_applicant",
            "pet_id",
            "applicant_id",
            unique=True,
            postgresql_where=text("status = 'pending'"),
        ),
        Index(
            "uq_adoption_applications_one_approved_per_pet",
            "pet_id",
            unique=True,
            postgresql_where=text("status = 'approved'"),
        ),
        Index("ix_adoption_applications_pet_id_status", "pet_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    pet_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("pets.id", ondelete="RESTRICT")
    )
    applicant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    status: Mapped[ApplicationStatus] = mapped_column(
        enum_column_type(ApplicationStatus, "application_status"),
        server_default=ApplicationStatus.PENDING.value,
    )
    housing_type: Mapped[HousingType] = mapped_column(
        enum_column_type(HousingType, "housing_type")
    )
    has_garden: Mapped[bool | None]
    other_pets: Mapped[str | None] = mapped_column(Text)
    experience: Mapped[str | None] = mapped_column(Text)
    message: Mapped[str | None] = mapped_column(Text)
    shelter_notes: Mapped[str | None] = mapped_column(Text)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    pet: Mapped[Pet] = relationship()
    applicant: Mapped[User] = relationship()


class Favourite(Base):
    __tablename__ = "favourites"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    pet_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("pets.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    pet: Mapped[Pet] = relationship()
