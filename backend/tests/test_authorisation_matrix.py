import re
import uuid
from enum import Enum

import pytest
from fastapi.testclient import TestClient

from app.main import app


class Access(Enum):
    PUBLIC = "public"
    AUTHENTICATED = "authenticated"
    ONBOARDED = "onboarded"
    ADOPTER = "adopter"
    SHELTER = "shelter"


MATRIX: dict[tuple[str, str], tuple[Access, int]] = {
    ("GET", "/health"): (Access.PUBLIC, 200),
    ("GET", "/pets"): (Access.PUBLIC, 200),
    ("GET", "/pets/{pet_id}"): (Access.PUBLIC, 404),
    ("POST", "/onboarding"): (Access.AUTHENTICATED, 422),
    ("GET", "/me"): (Access.ONBOARDED, 200),
    ("POST", "/pets/{pet_id}/applications"): (Access.ADOPTER, 422),
    ("GET", "/me/applications"): (Access.ADOPTER, 200),
    ("POST", "/applications/{application_id}/withdraw"): (Access.ADOPTER, 404),
    ("GET", "/me/adopted-pets"): (Access.ADOPTER, 200),
    ("PUT", "/pets/{pet_id}/favourite"): (Access.ADOPTER, 404),
    ("DELETE", "/pets/{pet_id}/favourite"): (Access.ADOPTER, 404),
    ("GET", "/me/favourites"): (Access.ADOPTER, 200),
    ("POST", "/pets"): (Access.SHELTER, 422),
    ("PATCH", "/pets/{pet_id}"): (Access.SHELTER, 422),
    ("POST", "/pets/{pet_id}/archive"): (Access.SHELTER, 404),
    ("GET", "/shelter/pets"): (Access.SHELTER, 200),
    ("GET", "/shelter/pets/{pet_id}"): (Access.SHELTER, 404),
    ("GET", "/shelter/applications"): (Access.SHELTER, 200),
    ("POST", "/applications/{application_id}/approve"): (Access.SHELTER, 404),
    ("POST", "/applications/{application_id}/reject"): (Access.SHELTER, 404),
    ("POST", "/pets/{pet_id}/mark-adopted"): (Access.SHELTER, 404),
    ("GET", "/shelter/dashboard"): (Access.SHELTER, 200),
    ("PUT", "/me/shelter"): (Access.SHELTER, 422),
    ("POST", "/pets/{pet_id}/vaccinations"): (Access.SHELTER, 422),
    ("PATCH", "/pets/{pet_id}/vaccinations/{vaccination_id}"): (Access.SHELTER, 422),
    ("DELETE", "/pets/{pet_id}/vaccinations/{vaccination_id}"): (Access.SHELTER, 404),
    ("POST", "/pets/{pet_id}/checkups"): (Access.SHELTER, 422),
    ("PATCH", "/pets/{pet_id}/checkups/{checkup_id}"): (Access.SHELTER, 422),
    ("DELETE", "/pets/{pet_id}/checkups/{checkup_id}"): (Access.SHELTER, 404),
    ("POST", "/pets/{pet_id}/photos"): (Access.SHELTER, 422),
    ("DELETE", "/pets/{pet_id}/photos/{photo_id}"): (Access.SHELTER, 404),
    ("POST", "/pets/{pet_id}/photos/{photo_id}/primary"): (Access.SHELTER, 404),
}
REQUIRES_LOGIN = {
    Access.AUTHENTICATED,
    Access.ONBOARDED,
    Access.ADOPTER,
    Access.SHELTER,
}
REQUIRES_PROFILE = {Access.ONBOARDED, Access.ADOPTER, Access.SHELTER}
WRONG_ROLE = {Access.ADOPTER: "shelter", Access.SHELTER: "adopter"}


def operations(*levels: Access) -> list[tuple[str, str]]:
    return sorted(key for key, (access, _) in MATRIX.items() if access in levels)


def send(client: TestClient, method: str, path: str):
    concrete = re.sub(r"\{[^}]+\}", lambda _: str(uuid.uuid4()), path)
    return client.request(method, concrete)


def test_every_openapi_operation_is_classified():
    documented = {
        (method.upper(), path)
        for path, items in app.openapi()["paths"].items()
        for method in items
    }
    assert set(MATRIX) == documented


@pytest.mark.parametrize(("method", "path"), operations(*REQUIRES_LOGIN))
def test_anonymous_requests_are_rejected_before_anything_else(method, path):
    response = send(TestClient(app), method, path)

    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(("method", "path"), operations(Access.PUBLIC))
def test_public_operations_need_no_login(api, method, path):
    expected = MATRIX[(method, path)][1]

    assert send(api, method, path).status_code == expected


@pytest.mark.parametrize(("method", "path"), operations(*REQUIRES_PROFILE))
def test_authenticated_users_without_a_profile_are_rejected(api, method, path):
    api.login(uuid.uuid4())

    response = send(api, method, path)

    assert (response.status_code, response.json()) == (
        403,
        {"detail": "Onboarding required"},
    )


@pytest.mark.parametrize(("method", "path"), operations(Access.ADOPTER, Access.SHELTER))
def test_the_other_role_is_forbidden(api, make_adopter, make_shelter, method, path):
    access = MATRIX[(method, path)][0]
    other = make_shelter() if WRONG_ROLE[access] == "shelter" else make_adopter()
    api.login(other)

    response = send(api, method, path)

    assert (response.status_code, response.json()) == (
        403,
        {"detail": "Insufficient permissions"},
    )


@pytest.mark.parametrize(
    ("method", "path"),
    operations(Access.AUTHENTICATED, Access.ONBOARDED, Access.ADOPTER, Access.SHELTER),
)
def test_permitted_callers_reach_the_operation(
    api, make_adopter, make_shelter, method, path
):
    access, expected = MATRIX[(method, path)]
    if access is Access.AUTHENTICATED:
        api.login(uuid.uuid4(), email="new@example.test")
    else:
        api.login(make_shelter() if access is Access.SHELTER else make_adopter())

    assert send(api, method, path).status_code == expected
