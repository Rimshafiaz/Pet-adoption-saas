from uuid import UUID

from app.application.exceptions import (
    AlreadyOnboardedError,
    EmailAlreadyRegisteredError,
    EmailRequiredError,
)
from app.application.ports import UnitOfWork, UserRepository
from app.application.schemas.user import OnboardingRequest
from app.domain.entities.user import Shelter, User


class UserService:
    def __init__(self, users: UserRepository, uow: UnitOfWork) -> None:
        self.users = users
        self.uow = uow

    def get(self, user_id: UUID) -> User | None:
        return self.users.get(user_id)

    def onboard(
        self, user_id: UUID, email: str | None, data: OnboardingRequest
    ) -> User:
        if email is None:
            raise EmailRequiredError
        if self.users.get(user_id) is not None:
            raise AlreadyOnboardedError
        shelter = (
            Shelter(**data.shelter.model_dump()) if data.shelter is not None else None
        )
        user = User(
            id=user_id,
            email=email,
            display_name=data.display_name,
            role=data.role,
            shelter=shelter,
        )
        try:
            self.users.add(user)
            self.uow.commit()
        except EmailAlreadyRegisteredError:
            self.uow.rollback()
            if self.users.get(user_id) is not None:
                raise AlreadyOnboardedError from None
            raise
        except Exception:
            self.uow.rollback()
            raise
        return user
