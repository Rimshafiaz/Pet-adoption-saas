from app.domain.exceptions import (
    AppError,
    BadRequestError,
    ConflictError,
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


class ShelterNotFoundError(NotFoundError):
    message = "Shelter not found"


class HealthRecordNotFoundError(NotFoundError):
    message = "Health record not found"


class AdoptionApplicationNotFoundError(NotFoundError):
    message = "Application not found"


class DuplicateAdoptionApplicationError(ConflictError):
    message = "You already have a pending application for this pet"


class PhotoNotFoundError(NotFoundError):
    message = "Photo not found"


class PhotoTooLargeError(AppError):
    message = "Photos must be 5 MB or smaller"


class UnsupportedPhotoTypeError(AppError):
    message = "Photos must be JPEG, PNG or WebP images"


class PhotoStorageNotConfiguredError(AppError):
    message = "Photo storage is not configured"


class PhotoStorageError(AppError):
    message = "Photo storage failed"
