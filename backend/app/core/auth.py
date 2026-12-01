import logging
from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.database import DbSession
from app.core.security import (
    SigningKeysUnavailableError,
    TokenClaims,
    TokenVerificationError,
    verify_access_token,
)
from app.models import User
from app.models.user import UserRole

logger = logging.getLogger(__name__)

bearer_scheme = HTTPBearer(auto_error=False)

UNAUTHENTICATED_HEADERS = {"WWW-Authenticate": "Bearer"}


def get_token_claims(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> TokenClaims:
    if credentials is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Not authenticated",
            headers=UNAUTHENTICATED_HEADERS,
        )
    try:
        return verify_access_token(credentials.credentials)
    except TokenVerificationError as exc:
        logger.info("Rejected access token: %s", exc)
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Invalid or expired token",
            headers=UNAUTHENTICATED_HEADERS,
        ) from exc
    except SigningKeysUnavailableError as exc:
        logger.error("Could not load Supabase signing keys: %s", exc.__cause__)
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Authentication service unavailable",
        ) from exc


CurrentClaims = Annotated[TokenClaims, Depends(get_token_claims)]


def get_current_user(claims: CurrentClaims, db: DbSession) -> User:
    user = db.get(User, claims.user_id)
    if user is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Onboarding required")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_role(role: UserRole) -> Callable[[User], User]:
    def check_role(user: CurrentUser) -> User:
        if user.role != role:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient permissions")
        return user

    return check_role


CurrentAdopter = Annotated[User, Depends(require_role(UserRole.ADOPTER))]
CurrentShelter = Annotated[User, Depends(require_role(UserRole.SHELTER))]
