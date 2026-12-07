from fastapi import APIRouter, status

from app.application.schemas.user import OnboardingRequest, UserRead
from app.core.auth import CurrentClaims
from app.core.database import DbSession
from app.dependencies import CurrentUser
from app.domain.entities.user import User
from app.services.users import onboard_user

router = APIRouter(tags=["users"])


@router.post(
    "/onboarding", response_model=UserRead, status_code=status.HTTP_201_CREATED
)
def complete_onboarding(
    payload: OnboardingRequest, claims: CurrentClaims, db: DbSession
) -> User:
    return onboard_user(db, claims.user_id, claims.email, payload)


@router.get("/me", response_model=UserRead)
def read_current_user(user: CurrentUser) -> User:
    return user
