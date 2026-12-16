import uuid

import pytest
from pydantic import ValidationError

from app.application.schemas.adoption_application import AdoptionApplicationCreate
from app.application.schemas.user import ShelterProfileIn, ShelterProfileUpdate
from app.domain.entities.user import Shelter, User
from app.domain.enums.users import UserRole

PROFILE = {
    "display_name": "Lahore Rescue",
    "city": "Lahore",
    "address": "12 Canal Road, Johar Town",
    "phone": "+92 300 1234567",
    "contact_email": "hello@lahorerescue.example",
    "description": "Dogs and cats",
}
NEW_PET = {"name": "Bella", "species": "dog", "sex": "female", "size": "medium"}
FORM = {
    "housing_type": "house",
    "has_garden": True,
    "other_pets": "None",
    "experience": "Grew up with dogs",
    "city": "Lahore",
    "contact_phone": "0300-7654321",
}


def keys_and_values(value) -> list[str]:
    if isinstance(value, dict):
        return [str(k) for k in value] + [
            item for v in value.values() for item in keys_and_values(v)
        ]
    if isinstance(value, list):
        return [item for v in value for item in keys_and_values(v)]
    return [str(value)]


@pytest.mark.parametrize(
    "phone", ["0300 1234567", "+92 300 1234567", "042-35761234", "1234567"]
)
def test_valid_phone_numbers_are_accepted(phone):
    assert ShelterProfileUpdate(**PROFILE | {"phone": phone}).phone == phone


@pytest.mark.parametrize(
    "phone", ["", "123", "phone me", "+92 300 12345678901234567", "0300 123456-"]
)
def test_invalid_phone_numbers_are_rejected(phone):
    with pytest.raises(ValidationError):
        ShelterProfileUpdate(**PROFILE | {"phone": phone})


@pytest.mark.parametrize("email", ["", "plain", "a@b", "a b@c.d", "@c.d"])
def test_invalid_contact_emails_are_rejected(email):
    with pytest.raises(ValidationError):
        ShelterProfileUpdate(**PROFILE | {"contact_email": email})


@pytest.mark.parametrize(
    "field", ["display_name", "city", "address", "phone", "contact_email"]
)
def test_profile_update_requires_every_contact_field(field):
    with pytest.raises(ValidationError):
        ShelterProfileUpdate(**{k: v for k, v in PROFILE.items() if k != field})


def test_profile_update_description_is_optional():
    data = {k: v for k, v in PROFILE.items() if k != "description"}
    assert ShelterProfileUpdate(**data).description is None


@pytest.mark.parametrize("field", ["role", "email", "id", "user_id"])
def test_profile_update_rejects_account_fields(field):
    with pytest.raises(ValidationError):
        ShelterProfileUpdate(**PROFILE | {field: "x"})


def test_onboarding_profile_still_accepts_the_previous_format():
    profile = ShelterProfileIn(city="Lahore", phone="0300 1234567")
    assert profile.address is None and profile.contact_email is None


def test_onboarding_profile_validates_new_fields_when_present():
    with pytest.raises(ValidationError):
        ShelterProfileIn(city="Lahore", contact_email="not-an-email")


def test_application_still_accepts_the_previous_format():
    form = AdoptionApplicationCreate(housing_type="house")
    assert form.city is None and form.contact_phone is None


def test_application_rejects_an_invalid_contact_phone():
    with pytest.raises(ValidationError):
        AdoptionApplicationCreate(housing_type="house", contact_phone="call me")


def test_update_shelter_profile_keeps_account_identity():
    user_id = uuid.uuid4()
    user = User(
        id=user_id,
        email="login@example.test",
        display_name="Old name",
        role=UserRole.SHELTER,
        shelter=Shelter(city="Leeds"),
    )
    user.update_shelter_profile(**{k: v for k, v in PROFILE.items()})
    assert (user.id, user.email, user.role) == (
        user_id,
        "login@example.test",
        UserRole.SHELTER,
    )
    assert user.display_name == "Lahore Rescue"
    assert user.shelter is not None and user.shelter.address == PROFILE["address"]


def test_adopters_have_no_shelter_profile_to_update():
    adopter = User(
        id=uuid.uuid4(),
        email="a@example.test",
        display_name="Ayesha",
        role=UserRole.ADOPTER,
    )
    with pytest.raises(ValueError):
        adopter.update_shelter_profile(**PROFILE)


def test_shelter_updates_its_own_public_details(api, make_shelter):
    shelter = make_shelter("Old name")
    api.login(shelter, email="login@example.test")
    before = api.get("/me").json()
    response = api.put("/me/shelter", json=PROFILE)
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == before["id"] and body["email"] == before["email"]
    assert body["role"] == "shelter"
    assert body["display_name"] == "Lahore Rescue"
    assert body["shelter"] == {
        "city": "Lahore",
        "address": "12 Canal Road, Johar Town",
        "phone": "+92 300 1234567",
        "contact_email": "hello@lahorerescue.example",
        "description": "Dogs and cats",
    }
    assert api.get("/me").json() == body


def test_profile_update_with_missing_fields_changes_nothing(api, make_shelter):
    shelter = make_shelter("Kept name")
    api.login(shelter)
    before = api.get("/me").json()
    partial = {k: v for k, v in PROFILE.items() if k != "contact_email"}
    assert api.put("/me/shelter", json=partial).status_code == 422
    assert api.get("/me").json() == before


def test_profile_update_cannot_target_another_shelter(api, make_shelter):
    mine, theirs = make_shelter("Mine"), make_shelter("Theirs")
    api.login(theirs)
    their_before = api.get("/me").json()
    api.login(mine)
    smuggled = PROFILE | {"user_id": str(theirs)}
    assert api.put("/me/shelter", json=smuggled).status_code == 422
    assert api.put("/me/shelter", json=PROFILE).status_code == 200
    api.login(theirs)
    assert api.get("/me").json() == their_before


def test_adopters_cannot_edit_shelter_details(api, make_adopter):
    adopter = make_adopter()
    api.login(adopter)
    assert api.put("/me/shelter", json=PROFILE).status_code == 403


def test_pet_page_shows_public_shelter_contact_without_login_email(api, make_shelter):
    shelter = make_shelter("Old name")
    api.login(shelter, email="login@example.test")
    login_email = api.get("/me").json()["email"]
    api.put("/me/shelter", json=PROFILE)
    pet_id = api.post("/pets", json=NEW_PET).json()["id"]
    api.login(None)
    body = api.get(f"/pets/{pet_id}").json()
    assert body["shelter"] == {
        "id": str(shelter),
        "name": "Lahore Rescue",
        "city": "Lahore",
        "address": "12 Canal Road, Johar Town",
        "phone": "+92 300 1234567",
        "contact_email": "hello@lahorerescue.example",
        "description": "Dogs and cats",
    }
    assert login_email not in keys_and_values(body)
    assert "email" not in keys_and_values(body)


def test_pet_page_leaves_missing_shelter_details_empty(api, make_shelter):
    shelter = make_shelter("Incomplete Shelter")
    api.login(shelter)
    pet_id = api.post("/pets", json=NEW_PET).json()["id"]
    api.login(None)
    shelter_info = api.get(f"/pets/{pet_id}").json()["shelter"]
    assert shelter_info["name"] == "Incomplete Shelter"
    assert shelter_info["city"] == "Leeds"
    assert shelter_info["address"] is None
    assert shelter_info["contact_email"] is None


def test_pet_list_does_not_include_shelter_contact(api, make_shelter):
    shelter = make_shelter()
    api.login(shelter)
    api.put("/me/shelter", json=PROFILE)
    api.post("/pets", json=NEW_PET)
    api.login(None)
    listing = api.get("/pets", params={"limit": 50}).json()
    assert PROFILE["contact_email"] not in keys_and_values(listing)


def test_application_contact_is_visible_only_to_applicant_and_owning_shelter(
    api, make_shelter, make_adopter
):
    shelter, other_shelter = make_shelter("Owner"), make_shelter("Other")
    adopter = make_adopter()
    api.login(shelter)
    pet_id = api.post("/pets", json=NEW_PET).json()["id"]
    api.login(adopter)
    created = api.post(f"/pets/{pet_id}/applications", json=FORM)
    assert created.status_code == 201
    assert created.json()["city"] == "Lahore"
    assert created.json()["contact_phone"] == "0300-7654321"
    mine = api.get("/me/applications").json()
    assert [(a["city"], a["contact_phone"]) for a in mine] == [
        ("Lahore", "0300-7654321")
    ]
    api.login(shelter)
    items = api.get("/shelter/applications").json()["items"]
    assert [(a["city"], a["contact_phone"]) for a in items] == [
        ("Lahore", "0300-7654321")
    ]
    api.login(other_shelter)
    assert api.get("/shelter/applications").json()["items"] == []
    api.login(None)
    assert "0300-7654321" not in keys_and_values(api.get(f"/pets/{pet_id}").json())


def test_previous_application_format_is_still_accepted(api, make_shelter, make_adopter):
    shelter, adopter = make_shelter(), make_adopter()
    api.login(shelter)
    pet_id = api.post("/pets", json=NEW_PET).json()["id"]
    api.login(adopter)
    response = api.post(
        f"/pets/{pet_id}/applications", json={"housing_type": "apartment"}
    )
    assert response.status_code == 201
    assert response.json()["city"] is None
    assert response.json()["contact_phone"] is None


def test_application_with_invalid_phone_is_rejected(api, make_shelter, make_adopter):
    shelter, adopter = make_shelter(), make_adopter()
    api.login(shelter)
    pet_id = api.post("/pets", json=NEW_PET).json()["id"]
    api.login(adopter)
    response = api.post(
        f"/pets/{pet_id}/applications", json=FORM | {"contact_phone": "call me"}
    )
    assert response.status_code == 422
    assert api.get("/me/applications").json() == []
