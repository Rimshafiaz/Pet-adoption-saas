import uuid

import pytest

ADOPTER = {"display_name": "Ayesha", "role": "adopter"}
SHELTER = {
    "display_name": "Lahore Rescue",
    "role": "shelter",
    "shelter": {"city": "Lahore", "phone": "0300 1234567"},
}


def new_account(api, email: str | None = "new@example.test") -> uuid.UUID:
    user_id = uuid.uuid4()
    api.login(user_id, email=email)
    return user_id


def test_adopter_onboarding_creates_profile(api):
    user_id = new_account(api)
    response = api.post("/onboarding", json=ADOPTER)
    assert response.status_code == 201
    body = response.json()
    assert body["id"] == str(user_id)
    assert (body["email"], body["display_name"], body["role"], body["shelter"]) == (
        "new@example.test",
        "Ayesha",
        "adopter",
        None,
    )


def test_shelter_onboarding_creates_shelter_details(api):
    new_account(api)
    response = api.post("/onboarding", json=SHELTER)
    assert response.status_code == 201
    assert response.json()["role"] == "shelter"
    assert response.json()["shelter"] == {
        "city": "Lahore",
        "address": None,
        "phone": "0300 1234567",
        "contact_email": None,
        "description": None,
    }


def test_repeat_onboarding_returns_409(api):
    new_account(api)
    assert api.post("/onboarding", json=ADOPTER).status_code == 201
    response = api.post("/onboarding", json=SHELTER)
    assert response.status_code == 409
    assert response.json() == {"detail": "User is already onboarded"}


def test_email_used_by_another_account_returns_409(api, make_adopter):
    existing = make_adopter()
    new_account(api, email=f"{existing}@example.test")
    response = api.post("/onboarding", json=ADOPTER)
    assert response.status_code == 409
    assert response.json() == {"detail": "Email address is already registered"}


def test_token_without_email_returns_400(api):
    new_account(api, email=None)
    response = api.post("/onboarding", json=ADOPTER)
    assert response.status_code == 400
    assert response.json() == {"detail": "An email address is required"}


@pytest.mark.parametrize(
    "payload",
    [
        {"display_name": "No details", "role": "shelter"},
        {**ADOPTER, "shelter": {"city": "Lahore"}},
        {**ADOPTER, "role": "admin"},
        {**ADOPTER, "is_admin": True},
    ],
)
def test_invalid_onboarding_payload_returns_422(api, payload):
    new_account(api)
    assert api.post("/onboarding", json=payload).status_code == 422


def test_me_returns_profile_of_onboarded_user(api, make_shelter):
    shelter_id = make_shelter("Madad Test Rescue")
    api.login(shelter_id)
    response = api.get("/me")
    assert response.status_code == 200
    body = response.json()
    assert (body["id"], body["display_name"], body["role"]) == (
        str(shelter_id),
        "Madad Test Rescue",
        "shelter",
    )
    assert body["shelter"]["city"] == "Leeds"


def test_me_before_onboarding_returns_403(api):
    new_account(api)
    response = api.get("/me")
    assert response.status_code == 403
    assert response.json() == {"detail": "Onboarding required"}


def test_me_without_login_returns_401(api):
    api.login(None)
    assert api.get("/me").status_code == 401
