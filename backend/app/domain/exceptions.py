class AppError(Exception):
    message = "Application error"

    def __init__(self, message: str | None = None) -> None:
        self.message = message or self.message
        super().__init__(self.message)


class NotFoundError(AppError):
    pass


class ConflictError(AppError):
    pass


class BadRequestError(AppError):
    pass


class FieldValidationError(AppError):
    def __init__(self, field: str, message: str) -> None:
        super().__init__(message)
        self.field = field


class PetNotEditableError(ConflictError):
    message = "Adopted or archived pets cannot be edited"


class PetNotArchivableError(ConflictError):
    message = "Only available pets can be archived"


class PetHealthLockedError(ConflictError):
    message = "Health records of adopted or archived pets cannot be changed"


class InvalidHealthRecordError(FieldValidationError):
    pass


class UnlistableAnimalError(FieldValidationError):
    pass


class PetNotAvailableError(ConflictError):
    message = "This pet is not available for adoption"


class PetNotReservedError(ConflictError):
    message = "This pet is not reserved"


class InvalidApplicationTransitionError(ConflictError):
    pass


class PetPhotosLockedError(ConflictError):
    message = "Photos of adopted or archived pets cannot be changed"


class PhotoLimitReachedError(ConflictError):
    message = "A pet can have at most 10 photos"
