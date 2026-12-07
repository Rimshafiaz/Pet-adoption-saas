from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.domain.exceptions import (
    AppError,
    BadRequestError,
    ConflictError,
    FieldValidationError,
    NotFoundError,
)

STATUS_CODES: dict[type[AppError], int] = {
    NotFoundError: status.HTTP_404_NOT_FOUND,
    ConflictError: status.HTTP_409_CONFLICT,
    BadRequestError: status.HTTP_400_BAD_REQUEST,
}


def detail_handler(
    status_code: int,
) -> Callable[[Request, AppError], Awaitable[JSONResponse]]:
    async def handle(request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse({"detail": exc.message}, status_code=status_code)

    return handle


async def field_validation_handler(
    request: Request, exc: FieldValidationError
) -> JSONResponse:
    return JSONResponse(
        {
            "detail": [
                {"type": "value_error", "loc": ["body", exc.field], "msg": exc.message}
            ]
        },
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
    )


def register_exception_handlers(app: FastAPI) -> None:
    for error_type, status_code in STATUS_CODES.items():
        app.add_exception_handler(error_type, detail_handler(status_code))
    app.add_exception_handler(FieldValidationError, field_validation_handler)
