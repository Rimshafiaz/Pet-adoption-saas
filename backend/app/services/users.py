import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Shelter, User
from app.models.user import UserRole
from app.schemas.user import OnboardingRequest


class AlreadyOnboardedError(Exception):
    pass


class EmailAlreadyRegisteredError(Exception):
    pass


def onboard_user(
    db: Session, user_id: uuid.UUID, email: str, data: OnboardingRequest
) -> User:
    if db.get(User, user_id) is not None:
        raise AlreadyOnboardedError

    user = User(id=user_id, email=email, display_name=data.display_name, role=data.role)
    if data.role == UserRole.SHELTER:
        user.shelter = Shelter(**data.shelter.model_dump())

    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if db.get(User, user_id) is not None:
            raise AlreadyOnboardedError from exc
        raise EmailAlreadyRegisteredError from exc

    db.refresh(user)
    return user
