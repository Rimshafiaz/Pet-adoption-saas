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


def create(api, shelter_id: uuid.UUID, **overrides) -> dict:
    api.login(shelter_id)
    response = api.post("/pets", json={**NEW_PET, **overrides})
    assert response.status_code == 201, response.text
    return response.json()


def all_public_items(api, **params) -> list[dict]:
    items: list[dict] = []
    while True:
        query = {**params, "limit": 50, "offset": len(items)}
        body = api.get("/pets", params=query).json()
        items.extend(body["items"])
        if not body["items"] or len(items) >= body["total"]:
            break
    assert len(items) == len({item["id"] for item in items}) == body["total"]
    return items


def public_total(api) -> int:
    api.login(None)
    return api.get("/pets").json()["total"]


def set_status(db, pet_id: str, status: str) -> None:
    adopted_at = "now()" if status == "adopted" else "NULL"
    db.execute(
        text(f"UPDATE pets SET status = :s, adopted_at = {adopted_at} WHERE id = :id"),
        {"s": status, "id": pet_id},
    )
    db.commit()


def test_create_requires_shelter_role(api, adopter):
    api.login(None)
    assert api.post("/pets", json=NEW_PET).status_code == 401
    api.login(adopter)
    assert api.post("/pets", json=NEW_PET).status_code == 403


def test_create_returns_pet_owned_by_caller(api, shelter):
    pet = create(api, shelter)
    assert pet["shelter_id"] == str(shelter)
    assert pet["status"] == "available"
    assert "adopter_id" not in pet and "adopted_at" not in pet


def test_create_rejects_workflow_fields(api, shelter):
    api.login(shelter)
    assert api.post("/pets", json={**NEW_PET, "status": "adopted"}).status_code == 422


def test_public_list_and_detail_need_no_login(api, shelter):
    before = public_total(api)
    pet = create(api, shelter)
    api.login(None)
    listing = api.get("/pets").json()
    assert listing["total"] == before + 1
    assert (listing["limit"], listing["offset"]) == (20, 0)
    own = [i["id"] for i in all_public_items(api) if i["shelter_id"] == str(shelter)]
    assert own == [pet["id"]]
    assert api.get(f"/pets/{pet['id']}").status_code == 200


def test_public_query_validation(api):
    api.login(None)
    assert api.get("/pets?status=archived").status_code == 422
    assert api.get("/pets?min_age_months=24&max_age_months=12").status_code == 422
    assert api.get("/pets?limit=500").status_code == 422
    assert api.get("/pets/not-a-uuid").status_code == 422


def test_public_filters_through_http(api, shelter):
    create(api, shelter, name="Puppy", age_months=4)
    create(api, shelter, name="Cat", species="cat", age_months=30)
    api.login(None)
    items = all_public_items(api, species="dog", max_age_months=12)
    assert [i["name"] for i in items if i["shelter_id"] == str(shelter)] == ["Puppy"]
    for item in items:
        assert item["species"] == "dog" and item["status"] == "available"
        assert item["age_months"] is not None and item["age_months"] <= 12


def test_archived_pets_hidden_publicly_but_visible_to_owner(api, db, shelter):
    before = public_total(api)
    pet = create(api, shelter)
    assert api.post(f"/pets/{pet['id']}/archive").json()["status"] == "archived"
    api.login(None)
    assert api.get(f"/pets/{pet['id']}").status_code == 404
    assert api.get("/pets").json()["total"] == before
    assert pet["id"] not in {item["id"] for item in all_public_items(api)}
    api.login(shelter)
    assert api.get(f"/shelter/pets/{pet['id']}").json()["status"] == "archived"
    own = api.get("/shelter/pets?status=archived").json()
    assert [p["id"] for p in own["items"]] == [pet["id"]]


def test_other_shelter_gets_404(api, shelter, other_shelter):
    pet = create(api, shelter)
    api.login(other_shelter)
    assert api.patch(f"/pets/{pet['id']}", json={"name": "Stolen"}).status_code == 404
    assert api.post(f"/pets/{pet['id']}/archive").status_code == 404
    assert api.get(f"/shelter/pets/{pet['id']}").status_code == 404
    assert api.get("/shelter/pets").json()["total"] == 0
    api.login(None)
    assert api.get(f"/pets/{pet['id']}").json()["name"] == "Bella"


def test_adopter_cannot_use_shelter_endpoints(api, shelter, adopter):
    pet = create(api, shelter)
    api.login(adopter)
    assert api.patch(f"/pets/{pet['id']}", json={"name": "X"}).status_code == 403
    assert api.post(f"/pets/{pet['id']}/archive").status_code == 403
    assert api.get("/shelter/pets").status_code == 403


def test_patch_updates_only_sent_fields(api, shelter):
    pet = create(api, shelter, temperament="Shy", age_months=12)
    response = api.patch(
        f"/pets/{pet['id']}", json={"temperament": "Calm", "age_months": None}
    )
    body = response.json()
    assert response.status_code == 200
    assert (body["name"], body["temperament"], body["age_months"]) == (
        "Bella",
        "Calm",
        None,
    )
    assert api.patch(f"/pets/{pet['id']}", json={"name": None}).status_code == 422
    assert (
        api.patch(f"/pets/{pet['id']}", json={"status": "adopted"}).status_code == 422
    )


@pytest.mark.parametrize("locked_status", ["adopted", "archived"])
def test_locked_pets_return_409_on_edit(api, db, shelter, locked_status):
    pet = create(api, shelter)
    set_status(db, pet["id"], locked_status)
    response = api.patch(f"/pets/{pet['id']}", json={"name": "Changed"})
    assert response.status_code == 409


def test_archive_reserved_pet_returns_409(api, db, shelter):
    pet = create(api, shelter)
    set_status(db, pet["id"], "reserved")
    assert api.post(f"/pets/{pet['id']}/archive").status_code == 409
