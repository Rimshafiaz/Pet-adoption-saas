from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, status

from app.core.auth import CurrentClaims
from app.core.database import DbSession
from app.domain.entities.user import User
from app.domain.enums.users import UserRole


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
