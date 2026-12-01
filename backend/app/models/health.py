import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.pet import Pet


class Vaccination(Base):
    __tablename__ = "vaccinations"
    __table_args__ = (
        CheckConstraint(
            "next_due_on IS NULL OR next_due_on >= administered_on",
            name="next_due_after_administered",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    pet_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("pets.id", ondelete="CASCADE"), index=True
    )
    vaccine_name: Mapped[str] = mapped_column(String(120))
    administered_on: Mapped[date]
    next_due_on: Mapped[date | None]
    administered_by: Mapped[str | None] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    pet: Mapped[Pet] = relationship(back_populates="vaccinations")


class HealthCheckup(Base):
    __tablename__ = "health_checkups"
    __table_args__ = (
        CheckConstraint("weight_kg > 0", name="weight_kg_positive"),
        CheckConstraint(
            "next_checkup_date IS NULL OR next_checkup_date >= checkup_date",
            name="next_checkup_after_checkup",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    pet_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("pets.id", ondelete="CASCADE"), index=True
    )
    checkup_date: Mapped[date]
    vet_name: Mapped[str | None] = mapped_column(String(120))
    weight_kg: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    vet_notes: Mapped[str | None] = mapped_column(Text)
    next_checkup_date: Mapped[date | None]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    pet: Mapped[Pet] = relationship(back_populates="health_checkups")
