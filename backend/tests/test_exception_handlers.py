import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.exception_handlers import register_exception_handlers
from app.domain.exceptions import (
    AppError,
    BadRequestError,
    ConflictError,
    FieldValidationError,
    NotFoundError,
)


class ThingMissingError(NotFoundError):
    message = "Thing not found"


ERRORS: dict[str, AppError] = {
    "not-found": ThingMissingError(),
    "conflict": ConflictError("Already done"),
    "bad-request": BadRequestError("Missing input"),
    "field": FieldValidationError("end", "end cannot be before start"),
    "unmapped": AppError("Not mapped"),
}


@pytest.fixture(scope="module")
def client() -> TestClient:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/raise/{name}")
    def raise_error(name: str) -> None:
        raise ERRORS[name]

    return TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize(
    ("name", "status_code", "detail"),
    [
        ("not-found", 404, "Thing not found"),
        ("conflict", 409, "Already done"),
        ("bad-request", 400, "Missing input"),
        (
            "field",
            422,
            [
                {
                    "type": "value_error",
                    "loc": ["body", "end"],
                    "msg": "end cannot be before start",
                }
            ],
        ),
    ],
)
def test_error_category_maps_to_status_and_body(client, name, status_code, detail):
    response = client.get(f"/raise/{name}")
    assert response.status_code == status_code
    assert response.json() == {"detail": detail}


def test_unmapped_app_error_is_a_server_error(client):
    assert client.get("/raise/unmapped").status_code == 500


def test_subclass_uses_its_default_message_unless_overridden():
    assert ThingMissingError().message == "Thing not found"
    assert str(ThingMissingError()) == "Thing not found"
    assert ThingMissingError("Other").message == "Other"
