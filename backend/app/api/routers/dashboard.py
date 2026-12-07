from fastapi import APIRouter

from app.api.dependencies import CurrentShelter, DashboardServiceDep
from app.application.schemas.dashboard import ShelterDashboard

router = APIRouter(tags=["dashboard"])


@router.get("/shelter/dashboard", response_model=ShelterDashboard)
def read_dashboard(
    shelter: CurrentShelter, service: DashboardServiceDep
) -> ShelterDashboard:
    return service.get(shelter.id)
