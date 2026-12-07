from app.domain.exceptions import BadRequestError, ConflictError, NotFoundError


class AlreadyOnboardedError(ConflictError):
    message = "User is already onboarded"


class EmailAlreadyRegisteredError(ConflictError):
    message = "Email address is already registered"


class EmailRequiredError(BadRequestError):
    message = "An email address is required"


class PetNotFoundError(NotFoundError):
    message = "Pet not found"


class HealthRecordNotFoundError(NotFoundError):
    message = "Health record not found"


class AdoptionApplicationNotFoundError(NotFoundError):
    message = "Application not found"


class DuplicateAdoptionApplicationError(ConflictError):
    message = "You already have a pending application for this pet"
