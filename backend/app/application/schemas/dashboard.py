import uuid
from datetime import date

from pydantic import BaseModel, ConfigDict

from app.application.schemas.adoption_application import ShelterAdoptionApplicationRead
from app.domain.enums.pets import PetStatus


class PetStatusCounts(BaseModel):
    model_config = ConfigDict(extra="forbid")

    available: int = 0
    reserved: int = 0
    adopted: int = 0
    archived: int = 0


class ApplicationStatusCounts(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pending: int = 0
    approved: int = 0
    adopted: int = 0
    rejected: int = 0
    withdrawn: int = 0


class UpcomingCheckup(BaseModel):
    pet_id: uuid.UUID
    pet_name: str
    pet_status: PetStatus
    last_checkup_date: date
    next_checkup_date: date
    overdue: bool


class OverdueVaccination(BaseModel):
    pet_id: uuid.UUID
    pet_name: str
    vaccine_name: str
    administered_on: date
    next_due_on: date


class ShelterDashboard(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    pets: PetStatusCounts
    applications: ApplicationStatusCounts
    recent_applications: list[ShelterAdoptionApplicationRead]
    upcoming_checkups: list[UpcomingCheckup]
    overdue_vaccinations: list[OverdueVaccination]
