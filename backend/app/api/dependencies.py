from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.auth import CurrentClaims
from app.application.services.adoption import AdoptionService
from app.application.services.dashboard import DashboardService
from app.application.services.health import HealthRecordService
from app.application.services.pets import PetService
from app.application.services.users import UserService
from app.domain.entities.user import User
from app.domain.enums.users import UserRole
from app.infrastructure.persistence.database import get_db
from app.infrastructure.persistence.repositories import (
    SqlAlchemyAdoptionApplicationRepository,
    SqlAlchemyHealthRecordRepository,
    SqlAlchemyPetRepository,
    SqlAlchemyShelterDashboardRepository,
    SqlAlchemyUserRepository,
)

DbSession = Annotated[Session, Depends(get_db)]


def get_user_service(db: DbSession) -> UserService:
    return UserService(SqlAlchemyUserRepository(db), db)


UserServiceDep = Annotated[UserService, Depends(get_user_service)]


def get_current_user(claims: CurrentClaims, users: UserServiceDep) -> User:
    user = users.get(claims.user_id)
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


def get_pet_service(db: DbSession) -> PetService:
    return PetService(
        SqlAlchemyPetRepository(db), SqlAlchemyAdoptionApplicationRepository(db), db
    )


def get_health_record_service(db: DbSession) -> HealthRecordService:
    return HealthRecordService(
        SqlAlchemyPetRepository(db), SqlAlchemyHealthRecordRepository(db), db
    )


def get_adoption_service(db: DbSession) -> AdoptionService:
    return AdoptionService(
        SqlAlchemyPetRepository(db), SqlAlchemyAdoptionApplicationRepository(db), db
    )


def get_dashboard_service(db: DbSession) -> DashboardService:
    return DashboardService(
        SqlAlchemyShelterDashboardRepository(db),
        SqlAlchemyAdoptionApplicationRepository(db),
    )


PetServiceDep = Annotated[PetService, Depends(get_pet_service)]
DashboardServiceDep = Annotated[DashboardService, Depends(get_dashboard_service)]
AdoptionServiceDep = Annotated[AdoptionService, Depends(get_adoption_service)]
HealthRecordServiceDep = Annotated[
    HealthRecordService, Depends(get_health_record_service)
]
