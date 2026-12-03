import uuid

import pytest
from sqlalchemy import text

NEW_PET = {"name": "Bella", "species": "dog", "sex": "female", "size": "medium"}
VACCINATION = {"vaccine_name": "Rabies", "administered_on": "2026-06-01"}


@pytest.fixture
def shelter(make_shelter) -> uuid.UUID:
    return make_shelter("Shelter A")


@pytest.fixture
def pet_id(api, shelter) -> str:
    api.login(shelter)
    return api.post("/pets", json=NEW_PET).json()["id"]


def set_status(db, pet_id: str, status: str) -> None:
    adopted_at = "now()" if status == "adopted" else "NULL"
    db.execute(
        text(f"UPDATE pets SET status = :s, adopted_at = {adopted_at} WHERE id = :id"),
        {"s": status, "id": pet_id},
    )
    db.commit()


def assert_error(response, status_code: int, detail) -> None:
    assert response.status_code == status_code
    assert response.json() == {"detail": detail}


def test_pet_not_found_body(api, make_shelter, pet_id):
    api.login(make_shelter("Shelter B"))
    for response in (
        api.patch(f"/pets/{pet_id}", json={"name": "X"}),
        api.post(f"/pets/{pet_id}/archive"),
        api.get(f"/shelter/pets/{pet_id}"),
        api.post(f"/pets/{pet_id}/vaccinations", json=VACCINATION),
        api.get(f"/pets/{uuid.uuid4()}"),
    ):
        assert_error(response, 404, "Pet not found")


def test_pet_not_editable_body(api, db, pet_id):
    set_status(db, pet_id, "adopted")
    assert_error(
        api.patch(f"/pets/{pet_id}", json={"name": "X"}),
        409,
        "Adopted or archived pets cannot be edited",
    )


def test_pet_not_archivable_body(api, db, pet_id):
    set_status(db, pet_id, "reserved")
    assert_error(
        api.post(f"/pets/{pet_id}/archive"),
        409,
        "Only available pets can be archived",
    )


def test_health_record_not_found_body(api, pet_id):
    for response in (
        api.patch(f"/pets/{pet_id}/vaccinations/{uuid.uuid4()}", json={}),
        api.delete(f"/pets/{pet_id}/checkups/{uuid.uuid4()}"),
    ):
        assert_error(response, 404, "Health record not found")


def test_health_locked_body(api, db, pet_id):
    set_status(db, pet_id, "archived")
    assert_error(
        api.post(f"/pets/{pet_id}/vaccinations", json=VACCINATION),
        409,
        "Health records of adopted or archived pets cannot be changed",
    )


def test_invalid_health_record_body(api, pet_id):
    record = api.post(f"/pets/{pet_id}/vaccinations", json=VACCINATION).json()
    response = api.patch(
        f"/pets/{pet_id}/vaccinations/{record['id']}",
        json={"next_due_on": "2026-05-01"},
    )
    assert_error(
        response,
        422,
        [
            {
                "type": "value_error",
                "loc": ["body", "next_due_on"],
                "msg": "next_due_on cannot be before administered_on",
            }
        ],
    )


def test_insufficient_permissions_body(api, make_adopter):
    api.login(make_adopter())
    assert_error(api.post("/pets", json=NEW_PET), 403, "Insufficient permissions")
