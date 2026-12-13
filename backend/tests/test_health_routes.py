import uuid

import pytest
from sqlalchemy import text

NEW_PET = {"name": "Bella", "species": "dog", "sex": "female", "size": "medium"}


@pytest.fixture
def shelter(make_shelter) -> uuid.UUID:
    return make_shelter("Shelter A")


@pytest.fixture
def other_shelter(make_shelter) -> uuid.UUID:
    return make_shelter("Shelter B")


@pytest.fixture
def adopter(make_adopter) -> uuid.UUID:
    return make_adopter()


@pytest.fixture
def pet_id(api, shelter) -> str:
    api.login(shelter)
    return api.post("/pets", json=NEW_PET).json()["id"]


def add(api, pet_id: str, kind: str, body: dict) -> dict:
    response = api.post(f"/pets/{pet_id}/{kind}", json=body)
    assert response.status_code == 201, response.text
    return response.json()


def test_write_endpoints_require_owning_shelter(api, pet_id, adopter, other_shelter):
    body = {"vaccine_name": "Rabies", "administered_on": "2026-06-01"}
    api.login(None)
    assert api.post(f"/pets/{pet_id}/vaccinations", json=body).status_code == 401
    api.login(adopter)
    assert api.post(f"/pets/{pet_id}/vaccinations", json=body).status_code == 403
    api.login(other_shelter)
    assert api.post(f"/pets/{pet_id}/vaccinations", json=body).status_code == 404


def test_public_detail_derives_last_and_next_checkup(api, shelter, pet_id):
    api.login(shelter)
    add(
        api,
        pet_id,
        "checkups",
        {"checkup_date": "2026-03-01", "next_checkup_date": "2026-09-01"},
    )
    add(
        api,
        pet_id,
        "checkups",
        {"checkup_date": "2026-11-01", "next_checkup_date": "2027-05-01"},
    )
    add(api, pet_id, "checkups", {"checkup_date": "2026-06-01", "weight_kg": "12.50"})
    add(
        api,
        pet_id,
        "vaccinations",
        {"vaccine_name": "Rabies", "administered_on": "2026-01-10"},
    )
    add(
        api,
        pet_id,
        "vaccinations",
        {"vaccine_name": "DHPP", "administered_on": "2026-04-02"},
    )

    api.login(None)
    detail = api.get(f"/pets/{pet_id}").json()
    assert detail["last_checkup_date"] == "2026-11-01"
    assert detail["next_checkup_date"] == "2027-05-01"
    assert [c["checkup_date"] for c in detail["health_checkups"]] == [
        "2026-11-01",
        "2026-06-01",
        "2026-03-01",
    ]
    assert [v["vaccine_name"] for v in detail["vaccinations"]] == ["DHPP", "Rabies"]
    assert detail["health_checkups"][1]["weight_kg"] == "12.50"


def test_next_checkup_is_null_when_latest_checkup_has_none(api, shelter, pet_id):
    api.login(shelter)
    add(
        api,
        pet_id,
        "checkups",
        {"checkup_date": "2026-03-01", "next_checkup_date": "2026-09-01"},
    )
    add(api, pet_id, "checkups", {"checkup_date": "2026-10-01"})
    detail = api.get(f"/pets/{pet_id}").json()
    assert (detail["last_checkup_date"], detail["next_checkup_date"]) == (
        "2026-10-01",
        None,
    )


def test_pet_without_checkups_has_null_derived_dates(api, pet_id):
    api.login(None)
    detail = api.get(f"/pets/{pet_id}").json()
    assert detail["health_checkups"] == [] and detail["vaccinations"] == []
    assert (detail["last_checkup_date"], detail["next_checkup_date"]) == (None, None)


def test_pet_list_does_not_include_health_records(api, shelter, pet_id):
    api.login(shelter)
    add(
        api,
        pet_id,
        "vaccinations",
        {"vaccine_name": "Rabies", "administered_on": "2026-06-01"},
    )
    item = api.get("/pets").json()["items"][0]
    assert "vaccinations" not in item and "last_checkup_date" not in item


def test_archived_pet_health_is_hidden_publicly_but_visible_to_owner(
    api, shelter, pet_id
):
    api.login(shelter)
    add(api, pet_id, "checkups", {"checkup_date": "2026-06-01", "vet_notes": "Healthy"})
    assert api.post(f"/pets/{pet_id}/archive").status_code == 200
    api.login(None)
    assert api.get(f"/pets/{pet_id}").status_code == 404
    api.login(shelter)
    own = api.get(f"/shelter/pets/{pet_id}").json()
    assert own["status"] == "archived"
    assert own["health_checkups"][0]["vet_notes"] == "Healthy"


def test_partial_update_with_invalid_combined_dates_returns_422(api, shelter, pet_id):
    api.login(shelter)
    record = add(
        api,
        pet_id,
        "vaccinations",
        {"vaccine_name": "Rabies", "administered_on": "2026-06-01"},
    )
    response = api.patch(
        f"/pets/{pet_id}/vaccinations/{record['id']}",
        json={"next_due_on": "2026-05-01"},
    )
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "next_due_on"]
    stored = api.get(f"/pets/{pet_id}").json()["vaccinations"][0]
    assert stored["next_due_on"] is None

    checkup = add(
        api,
        pet_id,
        "checkups",
        {"checkup_date": "2026-01-01", "next_checkup_date": "2026-03-01"},
    )
    response = api.patch(
        f"/pets/{pet_id}/checkups/{checkup['id']}", json={"checkup_date": "2026-04-01"}
    )
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "next_checkup_date"]


def test_schema_validation_errors_return_422(api, shelter, pet_id):
    api.login(shelter)
    future = {"vaccine_name": "Rabies", "administered_on": "2999-01-01"}
    assert api.post(f"/pets/{pet_id}/vaccinations", json=future).status_code == 422
    assert (
        api.post(
            f"/pets/{pet_id}/checkups",
            json={"checkup_date": "2026-01-01", "weight_kg": 0},
        ).status_code
        == 422
    )


def test_record_from_another_pet_returns_404(api, shelter, pet_id):
    api.login(shelter)
    other_pet = api.post("/pets", json={**NEW_PET, "name": "Max"}).json()["id"]
    record = add(api, other_pet, "checkups", {"checkup_date": "2026-06-01"})
    assert (
        api.patch(
            f"/pets/{pet_id}/checkups/{record['id']}", json={"vet_name": "X"}
        ).status_code
        == 404
    )
    assert api.delete(f"/pets/{pet_id}/checkups/{record['id']}").status_code == 404


def test_update_and_delete(api, shelter, pet_id):
    api.login(shelter)
    record = add(api, pet_id, "checkups", {"checkup_date": "2026-06-01"})
    updated = api.patch(
        f"/pets/{pet_id}/checkups/{record['id']}", json={"vet_name": "Dr Lee"}
    )
    assert updated.status_code == 200 and updated.json()["vet_name"] == "Dr Lee"
    assert api.delete(f"/pets/{pet_id}/checkups/{record['id']}").status_code == 204
    assert api.get(f"/pets/{pet_id}").json()["health_checkups"] == []


def test_adopted_pet_health_records_are_read_only(api, db, shelter, pet_id):
    api.login(shelter)
    record = add(
        api,
        pet_id,
        "vaccinations",
        {"vaccine_name": "Rabies", "administered_on": "2026-06-01"},
    )
    db.execute(
        text("UPDATE pets SET status = 'adopted', adopted_at = now() WHERE id = :id"),
        {"id": pet_id},
    )
    db.commit()
    body = {"vaccine_name": "DHPP", "administered_on": "2026-06-01"}
    assert api.post(f"/pets/{pet_id}/vaccinations", json=body).status_code == 409
    assert (
        api.patch(
            f"/pets/{pet_id}/vaccinations/{record['id']}", json={"vaccine_name": "X"}
        ).status_code
        == 409
    )
    assert api.delete(f"/pets/{pet_id}/vaccinations/{record['id']}").status_code == 409


def health_records(api, pet_id: str) -> tuple[list, list]:
    detail = api.get(f"/pets/{pet_id}").json()
    return detail["vaccinations"], detail["health_checkups"]


def test_another_shelter_cannot_add_change_or_delete_health_records(
    api, shelter, other_shelter, pet_id
):
    api.login(shelter)
    vaccination = add(
        api,
        pet_id,
        "vaccinations",
        {"vaccine_name": "Rabies", "administered_on": "2026-06-01"},
    )
    checkup = add(api, pet_id, "checkups", {"checkup_date": "2026-06-01"})
    before = health_records(api, pet_id)
    vaccination_path = f"/pets/{pet_id}/vaccinations/{vaccination['id']}"
    checkup_path = f"/pets/{pet_id}/checkups/{checkup['id']}"

    api.login(other_shelter)
    attempts = [
        api.post(
            f"/pets/{pet_id}/vaccinations",
            json={"vaccine_name": "Fake", "administered_on": "2026-07-01"},
        ),
        api.post(f"/pets/{pet_id}/checkups", json={"checkup_date": "2026-07-01"}),
        api.patch(vaccination_path, json={"vaccine_name": "Changed"}),
        api.delete(vaccination_path),
        api.patch(checkup_path, json={"vet_name": "Changed"}),
        api.delete(checkup_path),
    ]

    assert [(r.status_code, r.json()) for r in attempts] == [
        (404, {"detail": "Pet not found"})
    ] * 6
    assert health_records(api, pet_id) == before


def test_vaccination_from_another_pet_returns_404_and_is_unchanged(
    api, shelter, pet_id
):
    api.login(shelter)
    other_pet = api.post("/pets", json={**NEW_PET, "name": "Max"}).json()["id"]
    record = add(
        api,
        other_pet,
        "vaccinations",
        {"vaccine_name": "Rabies", "administered_on": "2026-06-01"},
    )
    path = f"/pets/{pet_id}/vaccinations/{record['id']}"

    attempts = [api.patch(path, json={"vaccine_name": "Changed"}), api.delete(path)]

    assert [(r.status_code, r.json()) for r in attempts] == [
        (404, {"detail": "Health record not found"})
    ] * 2
    assert health_records(api, other_pet) == ([record], [])
