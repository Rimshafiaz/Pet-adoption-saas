import uuid
from datetime import UTC, date, datetime, timedelta

from app.application.schemas.adoption_application import ShelterApplicationListParams
from app.application.schemas.dashboard import (
    ApplicationStatusCounts,
    OverdueVaccination,
    PetStatusCounts,
    UpcomingCheckup,
)
from app.application.services import dashboard as dashboard_module
from app.application.services.dashboard import DashboardService
from app.domain.enums.pets import PetStatus
from tests.test_application_services import InMemoryAdoptionApplicationRepository

SHELTER = uuid.uuid4()
LATE_EVENING_UTC = datetime(2026, 6, 15, 23, 30, tzinfo=UTC)


class FrozenDateTime(datetime):
    @classmethod
    def now(cls, tz=None):
        return LATE_EVENING_UTC.astimezone(tz)


class RecordingDashboardRepository:
    def __init__(self) -> None:
        self.calls: dict[str, dict] = {}

    def pet_counts(self, shelter_id):
        self.calls["pet_counts"] = {"shelter_id": shelter_id}
        return PetStatusCounts(available=2)

    def application_counts(self, shelter_id):
        self.calls["application_counts"] = {"shelter_id": shelter_id}
        return ApplicationStatusCounts(pending=1)

    def upcoming_checkups(self, shelter_id, **options) -> list[UpcomingCheckup]:
        self.calls["upcoming_checkups"] = {"shelter_id": shelter_id, **options}
        return []

    def overdue_vaccinations(self, shelter_id, **options) -> list[OverdueVaccination]:
        self.calls["overdue_vaccinations"] = {"shelter_id": shelter_id, **options}
        return []


class RecordingApplicationRepository(InMemoryAdoptionApplicationRepository):
    def list_for_shelter(self, shelter_id, params: ShelterApplicationListParams):
        self.requested = (shelter_id, params)
        return [], 0


def test_one_utc_date_is_computed_and_shared_by_both_health_queries(monkeypatch):
    monkeypatch.setattr(dashboard_module, "datetime", FrozenDateTime)
    dashboard = RecordingDashboardRepository()
    applications = RecordingApplicationRepository()

    result = DashboardService(dashboard, applications).get(SHELTER)

    checkups = dashboard.calls["upcoming_checkups"]
    vaccinations = dashboard.calls["overdue_vaccinations"]
    today = date(2026, 6, 15)
    assert checkups["as_of"] == vaccinations["as_of"] == today
    assert checkups["due_by"] == today + timedelta(days=30)
    assert checkups["pet_statuses"] == vaccinations["pet_statuses"]
    assert set(checkups["pet_statuses"]) == {PetStatus.AVAILABLE, PetStatus.RESERVED}
    assert checkups["limit"] == vaccinations["limit"] == 20
    assert result.pets == PetStatusCounts(available=2)
    assert result.applications == ApplicationStatusCounts(pending=1)


def test_explicit_date_is_used_and_every_section_is_scoped_to_the_shelter():
    dashboard = RecordingDashboardRepository()
    applications = RecordingApplicationRepository()
    as_of = date(2026, 6, 15)

    DashboardService(dashboard, applications).get(SHELTER, as_of=as_of)

    assert {call["shelter_id"] for call in dashboard.calls.values()} == {SHELTER}
    assert dashboard.calls["upcoming_checkups"]["as_of"] == as_of
    assert dashboard.calls["overdue_vaccinations"]["as_of"] == as_of
    shelter_id, params = applications.requested
    assert shelter_id == SHELTER
    assert (params.limit, params.offset, params.status, params.pet_id) == (
        5,
        0,
        None,
        None,
    )
