from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    FieldValidationError,
    NotFoundError,
)


class AlreadyOnboardedError(ConflictError):
    message = "User is already onboarded"


class EmailAlreadyRegisteredError(ConflictError):
    message = "Email address is already registered"


class EmailRequiredError(BadRequestError):
    message = "An email address is required"


class PetNotFoundError(NotFoundError):
    message = "Pet not found"


class PetNotEditableError(ConflictError):
    message = "Adopted or archived pets cannot be edited"


class PetNotArchivableError(ConflictError):
    message = "Only available pets can be archived"


class HealthRecordNotFoundError(NotFoundError):
    message = "Health record not found"


class PetHealthLockedError(ConflictError):
    message = "Health records of adopted or archived pets cannot be changed"


class InvalidHealthRecordError(FieldValidationError):
    pass
