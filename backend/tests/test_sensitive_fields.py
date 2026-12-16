import types
import uuid
from collections.abc import Iterator
from typing import Any, Union, get_args, get_origin

import pytest
from fastapi.routing import APIRoute, iter_route_contexts
from pydantic import BaseModel, ValidationError
from sqlalchemy import insert

from app.application.schemas.adoption_application import ShelterDecision
from app.application.schemas.user import OnboardingRequest
from app.infrastructure.persistence.tables import pet_photos
from app.main import app
from tests.test_authorisation_matrix import MATRIX, Access

NEVER_EXPOSED = {"cloudinary_public_id"}
SHELTER_ONLY = {"shelter_notes", "applicant", "applicant_id", "adopter_id", "email"}
OWN_ACCOUNT = {("GET", "/me"), ("POST", "/onboarding")}
OWN_ACCOUNT_FIELDS = {"email"}
SHELTER_VIEWS = [
    ("POST", "/applications/{application_id}/approve"),
    ("POST", "/applications/{application_id}/reject"),
    ("GET", "/shelter/applications"),
    ("GET", "/shelter/dashboard"),
]
PROTECTED_INPUTS = {
    "role",
    "shelter_id",
    "status",
    "adopter_id",
    "adopted_at",
    "id",
    "pet_id",
    "applicant_id",
    "created_at",
    "decided_at",
    "shelter_notes",
}
ALLOWED_INPUTS = {(OnboardingRequest, "role"), (ShelterDecision, "shelter_notes")}
NEW_PET = {"name": "Bella", "species": "dog", "sex": "female", "size": "medium"}
FORM = {"housing_type": "house"}


# OpenAPI response schemas


def schema_fields(schema: dict, components: dict, seen: frozenset = frozenset()):
    if "$ref" in schema:
        name = schema["$ref"].rsplit("/", 1)[-1]
        if name in seen:
            return set()
        return schema_fields(components[name], components, seen | {name})
    fields: set[str] = set()
    for key in ("anyOf", "oneOf", "allOf"):
        for option in schema.get(key, []):
            fields |= schema_fields(option, components, seen)
    for key in ("items", "additionalProperties"):
        if isinstance(schema.get(key), dict):
            fields |= schema_fields(schema[key], components, seen)
    for name, child in schema.get("properties", {}).items():
        fields |= {name} | schema_fields(child, components, seen)
    return fields


def response_fields() -> dict[tuple[str, str], set[str]]:
    spec = app.openapi()
    components = spec["components"]["schemas"]
    result = {}
    for path, operations in spec["paths"].items():
        for method, operation in operations.items():
            fields: set[str] = set()
            for status_code, response in operation["responses"].items():
                if status_code.startswith("2"):
                    for content in response.get("content", {}).values():
                        fields |= schema_fields(content["schema"], components)
            result[(method.upper(), path)] = fields
    return result


RESPONSE_FIELDS = response_fields()


def test_response_field_inventory_covers_every_classified_operation():
    assert set(RESPONSE_FIELDS) == set(MATRIX)


@pytest.mark.parametrize("operation", sorted(RESPONSE_FIELDS), ids=" ".join)
def test_storage_identifiers_are_never_exposed(operation):
    assert not RESPONSE_FIELDS[operation] & NEVER_EXPOSED


@pytest.mark.parametrize(
    "operation",
    sorted(op for op, (access, _) in MATRIX.items() if access is not Access.SHELTER),
    ids=" ".join,
)
def test_non_shelter_responses_hide_shelter_only_fields(operation):
    allowed = OWN_ACCOUNT_FIELDS if operation in OWN_ACCOUNT else set()
    assert not RESPONSE_FIELDS[operation] & (SHELTER_ONLY - allowed)


@pytest.mark.parametrize("operation", SHELTER_VIEWS, ids=" ".join)
def test_shelter_views_keep_notes_and_applicant_details(operation):
    assert MATRIX[operation][0] is Access.SHELTER
    assert {"shelter_notes", "applicant", "email"} <= RESPONSE_FIELDS[operation]


def test_legitimate_public_and_account_fields_are_kept():
    assert {
        "shelter_id",
        "status",
        "primary_photo_url",
        "photos",
        "url",
        "is_primary",
        "vaccinations",
        "health_checkups",
    } <= RESPONSE_FIELDS[("GET", "/pets/{pet_id}")]
    assert {"email", "role"} <= RESPONSE_FIELDS[("GET", "/me")]


# Request models


def models_in(annotation: Any) -> Iterator[type[BaseModel]]:
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        yield annotation
        for field in annotation.model_fields.values():
            yield from models_in(field.annotation)
    elif get_origin(annotation) in (Union, types.UnionType, list, dict, tuple):
        for argument in get_args(annotation):
            yield from models_in(argument)


def request_models() -> list[type[BaseModel]]:
    found: dict[str, type[BaseModel]] = {}
    for context in iter_route_contexts(app.routes):
        route = context.original_route
        if isinstance(route, APIRoute):
            for param in route.dependant.body_params:
                for model in models_in(param.field_info.annotation):
                    found[model.__qualname__] = model
    return [found[name] for name in sorted(found)]


REQUEST_MODELS = request_models()


def test_request_model_inventory_includes_nested_models():
    names = {model.__name__ for model in REQUEST_MODELS}
    assert {
        "OnboardingRequest",
        "ShelterProfileIn",
        "ShelterProfileUpdate",
        "PetCreate",
        "PetUpdate",
    } <= names
    assert len(REQUEST_MODELS) == 11


@pytest.mark.parametrize("model", REQUEST_MODELS, ids=lambda m: m.__name__)
def test_request_models_reject_unknown_fields(model):
    assert extra_forbidden(model, "unexpected_field")


@pytest.mark.parametrize("model", REQUEST_MODELS, ids=lambda m: m.__name__)
@pytest.mark.parametrize("field", sorted(PROTECTED_INPUTS))
def test_protected_fields_cannot_be_mass_assigned(model, field):
    if (model, field) in ALLOWED_INPUTS:
        assert field in model.model_fields
    else:
        assert field not in model.model_fields
        assert extra_forbidden(model, field)


def extra_forbidden(model: type[BaseModel], field: str) -> bool:
    with pytest.raises(ValidationError) as raised:
        model.model_validate({field: "x"})
    return any(
        error["type"] == "extra_forbidden" and error["loc"] == (field,)
        for error in raised.value.errors()
    )


# Real responses


def walk(value: Any) -> Iterator[tuple[str | None, Any]]:
    if isinstance(value, dict):
        for key, child in value.items():
            yield key, child
            yield from walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk(child)
    else:
        yield None, value


def assert_free_of(body: Any, keys: set[str], values: set[str]) -> None:
    found_keys = {key for key, _ in walk(body) if key in keys}
    found_values = {
        str(v) for _, v in walk(body) if any(m in str(v) for m in values if m)
    }
    assert (found_keys, found_values) == (set(), set()), body


def test_adopter_and_public_responses_never_carry_private_markers(
    api, db, make_shelter, make_adopter
):
    shelter, adopter, other = make_shelter(), make_adopter(), make_adopter("Other")
    marker = uuid.uuid4().hex
    photo_marker = f"pet-adoption/test/secret-{marker}"
    rejection_note = f"rejection-note-{marker}"
    approval_note = f"approval-note-{marker}"

    api.login(shelter)
    first = api.post("/pets", json=NEW_PET).json()["id"]
    second = api.post("/pets", json={**NEW_PET, "name": "Max"}).json()["id"]
    for pet in (first, second):
        db.execute(
            insert(pet_photos).values(
                pet_id=pet,
                url=f"https://res.cloudinary.com/demo/image/upload/v1/{pet}.jpg",
                cloudinary_public_id=f"{photo_marker}-{pet}",
                is_primary=True,
            )
        )
    db.commit()

    def apply(user, pet):
        api.login(user)
        response = api.post(f"/pets/{pet}/applications", json=FORM)
        assert response.status_code == 201, response.text
        return response.json()

    rejected = apply(adopter, first)["id"]
    apply(other, first)
    approved = apply(adopter, second)["id"]
    apply(other, second)
    api.login(shelter)
    for application, action, note in (
        (rejected, "reject", rejection_note),
        (approved, "approve", approval_note),
    ):
        response = api.post(
            f"/applications/{application}/{action}", json={"shelter_notes": note}
        )
        assert response.status_code == 200, response.text
        assert response.json()["shelter_notes"] == note
    assert api.post(f"/pets/{second}/mark-adopted").status_code == 200

    resubmitted = apply(adopter, first)
    api.login(adopter)
    withdrawn = api.post(f"/applications/{resubmitted['id']}/withdraw")
    assert api.put(f"/pets/{first}/favourite").status_code == 204
    adopter_views = {
        "submit": resubmitted,
        "withdraw": withdrawn.json(),
        "my applications": api.get("/me/applications").json(),
        "my favourites": api.get("/me/favourites").json(),
        "my adopted pets": api.get("/me/adopted-pets").json(),
    }
    api.login(None)
    public_views = {
        "list": api.get("/pets", params={"limit": 100}).json(),
        "first": api.get(f"/pets/{first}").json(),
        "second": api.get(f"/pets/{second}").json(),
    }

    assert {a["status"] for a in adopter_views["my applications"]} == {
        "rejected",
        "approved",
        "withdrawn",
    }
    assert [p["id"] for p in adopter_views["my adopted pets"]] == [second]
    assert public_views["first"]["photos"] and public_views["second"]["photos"]
    for view in (*adopter_views.values(), *public_views.values()):
        assert_free_of(
            view,
            keys=SHELTER_ONLY | NEVER_EXPOSED,
            values={
                photo_marker,
                rejection_note,
                approval_note,
                str(other),
                f"{other}@example.test",
            },
        )


# Mass assignment over HTTP


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("status", "adopted"),
        ("adopter_id", str(uuid.uuid4())),
        ("adopted_at", "2026-01-01T00:00:00Z"),
        ("shelter_id", str(uuid.uuid4())),
    ],
    ids=["status", "adopter_id", "adopted_at", "shelter_id"],
)
def test_pet_update_rejects_workflow_and_ownership_fields(
    api, make_shelter, field, value
):
    api.login(make_shelter())
    pet = api.post("/pets", json=NEW_PET).json()["id"]
    before = api.get(f"/shelter/pets/{pet}").json()

    response = api.patch(f"/pets/{pet}", json={"name": "Renamed", field: value})

    assert response.status_code == 422
    assert [(e["type"], e["loc"]) for e in response.json()["detail"]] == [
        ("extra_forbidden", ["body", field])
    ]
    assert api.get(f"/shelter/pets/{pet}").json() == before


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("shelter_id", str(uuid.uuid4())),
        ("status", "adopted"),
        ("id", str(uuid.uuid4())),
    ],
    ids=["shelter_id", "status", "id"],
)
def test_onboarding_rejects_protected_fields_and_creates_no_account(api, field, value):
    api.login(uuid.uuid4(), email="new@example.test")

    response = api.post(
        "/onboarding",
        json={"display_name": "Ayesha", "role": "adopter", field: value},
    )

    assert response.status_code == 422
    assert [(e["type"], e["loc"]) for e in response.json()["detail"]] == [
        ("extra_forbidden", ["body", field])
    ]
    assert (api.get("/me").status_code, api.get("/me").json()) == (
        403,
        {"detail": "Onboarding required"},
    )
