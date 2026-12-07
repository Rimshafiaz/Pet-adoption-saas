from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from app.application.ports import (
    AdoptionApplicationRepository,
    ShelterDashboardRepository,
)
from app.application.schemas.adoption_application import ShelterApplicationListParams
from app.application.schemas.dashboard import ShelterDashboard
from app.domain.enums.pets import PetStatus

PETS_IN_CARE = (PetStatus.AVAILABLE, PetStatus.RESERVED)
CHECKUP_WINDOW = timedelta(days=30)
ALERT_LIMIT = 20
RECENT_APPLICATIONS = 5


class DashboardService:
    def __init__(
        self,
        dashboard: ShelterDashboardRepository,
        applications: AdoptionApplicationRepository,
    ) -> None:
        self.dashboard = dashboard
        self.applications = applications

    def get(self, shelter_id: UUID, as_of: date | None = None) -> ShelterDashboard:
        today = as_of if as_of is not None else datetime.now(UTC).date()
        recent, _ = self.applications.list_for_shelter(
            shelter_id, ShelterApplicationListParams(limit=RECENT_APPLICATIONS)
        )
        return ShelterDashboard.model_validate(
            {
                "pets": self.dashboard.pet_counts(shelter_id),
                "applications": self.dashboard.application_counts(shelter_id),
                "recent_applications": recent,
                "upcoming_checkups": self.dashboard.upcoming_checkups(
                    shelter_id,
                    pet_statuses=PETS_IN_CARE,
                    as_of=today,
                    due_by=today + CHECKUP_WINDOW,
                    limit=ALERT_LIMIT,
                ),
                "overdue_vaccinations": self.dashboard.overdue_vaccinations(
                    shelter_id,
                    pet_statuses=PETS_IN_CARE,
                    as_of=today,
                    limit=ALERT_LIMIT,
                ),
            }
        )
