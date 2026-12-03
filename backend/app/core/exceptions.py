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
