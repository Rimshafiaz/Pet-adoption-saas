from fastapi import APIRouter, status

from app.api.auth import CurrentClaims
from app.api.dependencies import CurrentShelter, CurrentUser, UserServiceDep
from app.application.schemas.user import (
    OnboardingRequest,
    ShelterProfileUpdate,
    UserRead,
)
from app.domain.entities.user import User

router = APIRouter(tags=["users"])


@router.post(
    "/onboarding", response_model=UserRead, status_code=status.HTTP_201_CREATED
)
def complete_onboarding(
    payload: OnboardingRequest, claims: CurrentClaims, service: UserServiceDep
) -> User:
    return service.onboard(claims.user_id, claims.email, payload)


@router.get("/me", response_model=UserRead)
def read_current_user(user: CurrentUser) -> User:
    return user


@router.put("/me/shelter", response_model=UserRead)
def update_shelter_profile(
    payload: ShelterProfileUpdate, shelter: CurrentShelter, service: UserServiceDep
) -> User:
    return service.update_shelter_profile(shelter.id, payload)
