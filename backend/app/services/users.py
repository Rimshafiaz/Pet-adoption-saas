import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.entities.user import Shelter, User
from app.exceptions import (
    AlreadyOnboardedError,
    EmailAlreadyRegisteredError,
    EmailRequiredError,
)
from app.schemas.user import OnboardingRequest


def onboard_user(
    db: Session, user_id: uuid.UUID, email: str | None, data: OnboardingRequest
) -> User:
    if email is None:
        raise EmailRequiredError
    if db.get(User, user_id) is not None:
        raise AlreadyOnboardedError

    shelter = Shelter(**data.shelter.model_dump()) if data.shelter is not None else None
    user = User(
        id=user_id,
        email=email,
        display_name=data.display_name,
        role=data.role,
        shelter=shelter,
    )

    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if db.get(User, user_id) is not None:
            raise AlreadyOnboardedError from exc
        raise EmailAlreadyRegisteredError from exc

    return user
