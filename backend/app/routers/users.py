from fastapi import APIRouter, HTTPException, status

from app.core.auth import CurrentClaims, CurrentUser
from app.core.database import DbSession
from app.models import User
from app.schemas.user import OnboardingRequest, UserRead
from app.services.users import (
    AlreadyOnboardedError,
    EmailAlreadyRegisteredError,
    onboard_user,
)

router = APIRouter(tags=["users"])


@router.post(
    "/onboarding", response_model=UserRead, status_code=status.HTTP_201_CREATED
)
def complete_onboarding(
    payload: OnboardingRequest, claims: CurrentClaims, db: DbSession
) -> User:
    if claims.email is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "An email address is required")
    try:
        return onboard_user(db, claims.user_id, claims.email, payload)
    except AlreadyOnboardedError:
        raise HTTPException(status.HTTP_409_CONFLICT, "User is already onboarded")
    except EmailAlreadyRegisteredError:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Email address is already registered"
        )


@router.get("/me", response_model=UserRead)
def read_current_user(user: CurrentUser) -> User:
    return user
