import uuid
from collections.abc import Iterator
from contextlib import contextmanager

import pytest
from sqlalchemy import event, insert, text

from app.infrastructure.persistence.tables import adoption_applications

NEW_PET = {"name": "Bella", "species": "dog", "sex": "female", "size": "medium"}
FORM = {"housing_type": "house", "has_garden": True, "message": "Big garden"}

NOT_AVAILABLE = {"detail": "This pet is not available for adoption"}
COMPLETED = {"detail": "The adoption has already been completed"}
NOT_FOUND = {"detail": "Application not found"}


@pytest.fixture
def shelter(make_shelter) -> uuid.UUID:
    return make_shelter("Shelter A")


@pytest.fixture
def pet_id(api, shelter) -> str:
    api.login(shelter)
    return api.post("/pets", json=NEW_PET).json()["id"]


def apply(api, adopter: uuid.UUID, pet_id: str, **form):
    api.login(adopter)
    return api.post(f"/pets/{pet_id}/applications", json=FORM | form)


def decide(api, shelter: uuid.UUID, application_id: str, action: str, **body):
    api.login(shelter)
    return api.post(f"/applications/{application_id}/{action}", json=body or None)


def pet_status(api, shelter: uuid.UUID, pet_id: str) -> str:
    api.login(shelter)
    return api.get(f"/shelter/pets/{pet_id}").json()["status"]


def assert_adopter_view(body: dict) -> None:
    assert "shelter_notes" not in body
    assert "applicant" not in body


def test_full_adoption_lifecycle(api, make_adopter, shelter, pet_id):
    first, second = make_adopter("Ali"), make_adopter("Sara")

    submitted = apply(api, first, pet_id)
    assert submitted.status_code == 201
    first_id = submitted.json()["id"]
    assert submitted.json()["status"] == "pending"
    assert submitted.json()["pet"] == {
        "id": pet_id,
        "name": "Bella",
        "species": "dog",
        "status": "available",
    }
    assert_adopter_view(submitted.json())
    second_id = apply(api, second, pet_id).json()["id"]

    api.login(shelter)
    listing = api.get("/shelter/applications", params={"pet_id": pet_id}).json()
    assert listing["total"] == 2
    by_id = {item["id"]: item for item in listing["items"]}
    assert by_id[first_id]["applicant"] == {
        "id": str(first),
        "display_name": "Ali",
        "email": f"{first}@example.test",
    }
    assert by_id[first_id]["shelter_notes"] is None

    approved = decide(api, shelter, first_id, "approve", shelter_notes="Home visit OK")
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    assert approved.json()["shelter_notes"] == "Home visit OK"
    assert approved.json()["decided_at"] is not None
    assert pet_status(api, shelter, pet_id) == "reserved"

    late = apply(api, make_adopter("Late"), pet_id)
    assert (late.status_code, late.json()) == (409, NOT_AVAILABLE)

    api.login(shelter)
    adopted = api.post(f"/pets/{pet_id}/mark-adopted")
    assert adopted.status_code == 200
    assert adopted.json()["status"] == "adopted"

    api.login(first)
    mine = api.get("/me/applications").json()
    assert [(a["id"], a["status"]) for a in mine] == [(first_id, "approved")]
    assert_adopter_view(mine[0])
    assert [p["id"] for p in api.get("/me/adopted-pets").json()] == [pet_id]

    api.login(second)
    theirs = api.get("/me/applications").json()
    assert [(a["id"], a["status"]) for a in theirs] == [(second_id, "rejected")]
    assert theirs[0]["decided_at"] is not None
    assert api.get("/me/adopted-pets").json() == []


def test_one_pending_application_per_adopter_and_pet(api, make_adopter, pet_id):
    adopter = make_adopter()
    first = apply(api, adopter, pet_id)

    duplicate = apply(api, adopter, pet_id)
    assert (duplicate.status_code, duplicate.json()) == (
        409,
        {"detail": "You already have a pending application for this pet"},
    )

    assert api.post(f"/applications/{first.json()['id']}/withdraw").status_code == 200
    assert apply(api, adopter, pet_id).status_code == 201


def test_only_one_application_can_be_approved(api, make_adopter, shelter, pet_id):
    first = apply(api, make_adopter(), pet_id).json()["id"]
    second = apply(api, make_adopter(), pet_id).json()["id"]
    assert decide(api, shelter, first, "approve").status_code == 200

    blocked = decide(api, shelter, second, "approve")
    assert (blocked.status_code, blocked.json()) == (409, NOT_AVAILABLE)
    again = decide(api, shelter, first, "approve")
    assert again.json() == {"detail": "Only pending applications can be approved"}


@pytest.mark.parametrize("closing", ["withdraw", "reject"])
def test_closing_an_approval_releases_the_pet_for_another_applicant(
    api, make_adopter, shelter, pet_id, closing
):
    adopter = make_adopter()
    first = apply(api, adopter, pet_id).json()["id"]
    second = apply(api, make_adopter(), pet_id).json()["id"]
    decide(api, shelter, first, "approve")

    if closing == "withdraw":
        api.login(adopter)
        closed = api.post(f"/applications/{first}/withdraw")
    else:
        closed = decide(api, shelter, first, "reject")
    assert closed.json()["status"] == (
        "withdrawn" if closing == "withdraw" else "rejected"
    )
    assert pet_status(api, shelter, pet_id) == "available"
    assert decide(api, shelter, second, "approve").status_code == 200


def test_approval_cannot_be_closed_after_adoption(api, make_adopter, shelter, pet_id):
    adopter = make_adopter()
    application = apply(api, adopter, pet_id).json()["id"]
    decide(api, shelter, application, "approve")
    api.post(f"/pets/{pet_id}/mark-adopted")

    api.login(adopter)
    withdraw = api.post(f"/applications/{application}/withdraw")
    revoke = decide(api, shelter, application, "reject")

    assert (withdraw.status_code, withdraw.json()) == (409, COMPLETED)
    assert (revoke.status_code, revoke.json()) == (409, COMPLETED)
    assert pet_status(api, shelter, pet_id) == "adopted"


def test_terminal_applications_stay_terminal(api, make_adopter, shelter, pet_id):
    application = apply(api, make_adopter(), pet_id).json()["id"]
    decide(api, shelter, application, "reject")

    for action, message in [
        ("approve", "Only pending applications can be approved"),
        ("reject", "Only pending or approved applications can be rejected"),
    ]:
        response = decide(api, shelter, application, action)
        assert (response.status_code, response.json()) == (409, {"detail": message})


@pytest.mark.parametrize("closed_by", ["shelter", "adopter"])
def test_closed_applications_cannot_be_withdrawn(
    api, make_adopter, shelter, pet_id, closed_by
):
    adopter = make_adopter()
    application = apply(api, adopter, pet_id).json()["id"]
    if closed_by == "shelter":
        decide(api, shelter, application, "reject")
    else:
        api.login(adopter)
        api.post(f"/applications/{application}/withdraw")

    api.login(adopter)
    response = api.post(f"/applications/{application}/withdraw")

    assert (response.status_code, response.json()) == (
        409,
        {"detail": "Only pending or approved applications can be withdrawn"},
    )


def test_rejection_notes_are_visible_only_to_the_shelter(
    api, make_adopter, shelter, pet_id
):
    adopter = make_adopter()
    application = apply(api, adopter, pet_id).json()["id"]

    rejected = decide(
        api, shelter, application, "reject", shelter_notes="Garden too small"
    )

    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"
    assert rejected.json()["shelter_notes"] == "Garden too small"
    listing = api.get("/shelter/applications", params={"pet_id": pet_id}).json()
    assert [item["shelter_notes"] for item in listing["items"]] == ["Garden too small"]
    api.login(adopter)
    mine = api.get("/me/applications").json()
    assert [item["status"] for item in mine] == ["rejected"]
    assert_adopter_view(mine[0])


def test_mark_adopted_requires_a_reserved_pet(api, shelter, pet_id):
    api.login(shelter)
    response = api.post(f"/pets/{pet_id}/mark-adopted")
    assert (response.status_code, response.json()) == (
        409,
        {"detail": "This pet is not reserved"},
    )


def test_archiving_rejects_pending_applications(api, make_adopter, shelter, pet_id):
    adopter = make_adopter()
    apply(api, adopter, pet_id)

    api.login(shelter)
    assert api.post(f"/pets/{pet_id}/archive").json()["status"] == "archived"

    api.login(adopter)
    assert [a["status"] for a in api.get("/me/applications").json()] == ["rejected"]
    archived = apply(api, adopter, pet_id)
    assert (archived.status_code, archived.json()) == (404, {"detail": "Pet not found"})


def test_roles_and_ownership_are_enforced(
    api, make_adopter, make_shelter, shelter, pet_id
):
    adopter, stranger = make_adopter(), make_adopter()
    application = apply(api, adopter, pet_id).json()["id"]
    api.login(shelter)
    [before] = api.get("/shelter/applications").json()["items"]

    forbidden = {"detail": "Insufficient permissions"}
    api.login(adopter)
    assert api.post(f"/applications/{application}/approve").json() == forbidden
    assert api.get("/shelter/applications").json() == forbidden
    api.login(shelter)
    assert api.post(f"/pets/{pet_id}/applications", json=FORM).json() == forbidden

    other_shelter = make_shelter("Shelter B")
    for action in ("approve", "reject"):
        response = decide(api, other_shelter, application, action)
        assert (response.status_code, response.json()) == (404, NOT_FOUND)
    assert api.post(f"/pets/{pet_id}/mark-adopted").json() == {
        "detail": "Pet not found"
    }
    assert api.get("/shelter/applications").json()["total"] == 0

    api.login(stranger)
    response = api.post(f"/applications/{application}/withdraw")
    assert (response.status_code, response.json()) == (404, NOT_FOUND)

    api.login(None)
    assert api.get("/me/applications").status_code == 401
    assert pet_status(api, shelter, pet_id) == "available"
    assert api.get("/shelter/applications").json()["items"] == [before]
    assert before["status"] == "pending"


def test_adopters_cannot_set_shelter_notes_or_invalid_fields(api, make_adopter, pet_id):
    adopter = make_adopter()
    with_notes = apply(api, adopter, pet_id, shelter_notes="I am great")
    bad_housing = apply(api, adopter, pet_id, housing_type="castle")

    assert with_notes.status_code == 422
    assert bad_housing.status_code == 422


def test_shelter_list_filters_by_status_and_paginates(
    api, make_adopter, shelter, pet_id
):
    ids = [apply(api, make_adopter(), pet_id).json()["id"] for _ in range(3)]
    decide(api, shelter, ids[0], "reject")

    api.login(shelter)
    pending = api.get("/shelter/applications", params={"status": "pending"}).json()
    page = api.get(
        "/shelter/applications", params={"pet_id": pet_id, "limit": 2, "offset": 0}
    ).json()

    assert {item["id"] for item in pending["items"]} == set(ids[1:])
    assert (page["total"], len(page["items"]), page["limit"]) == (3, 2, 2)
    everything = api.get(
        "/shelter/applications", params={"pet_id": pet_id, "limit": 50}
    ).json()["items"]
    assert [item["id"] for item in page["items"]] == [
        item["id"] for item in everything[:2]
    ]
    assert {item["id"] for item in everything} == set(ids)


@contextmanager
def recorded_locks(db) -> Iterator[list[str]]:
    statements: list[str] = []

    def record(conn, cursor, statement, *args) -> None:
        flat = " ".join(statement.split())
        if flat.startswith("SELECT"):
            statements.append(flat)

    event.listen(db.get_bind(), "before_cursor_execute", record)
    try:
        yield statements
    finally:
        event.remove(db.get_bind(), "before_cursor_execute", record)


def lock_order(statements: list[str]) -> list[str]:
    order = []
    for statement in statements:
        if "FOR UPDATE" in statement:
            table = statement.split(" FROM ")[1].split()[0]
            order.append(table)
    return order


def test_every_adoption_write_locks_the_pet_before_its_applications(
    api, db, make_adopter, shelter, pet_id
):
    adopter = make_adopter()
    application = apply(api, adopter, pet_id).json()["id"]
    apply(api, make_adopter(), pet_id)
    with recorded_locks(db) as approve:
        decide(api, shelter, application, "approve")
    with recorded_locks(db) as complete:
        api.post(f"/pets/{pet_id}/mark-adopted")

    api.login(shelter)
    other_pet = api.post("/pets", json=NEW_PET).json()["id"]
    withdrawn = apply(api, adopter, other_pet).json()["id"]
    with recorded_locks(db) as withdraw:
        api.post(f"/applications/{withdrawn}/withdraw")
    apply(api, adopter, other_pet)
    api.login(shelter)
    with recorded_locks(db) as archive:
        api.post(f"/pets/{other_pet}/archive")

    assert lock_order(approve) == ["pets", "adoption_applications"]
    assert lock_order(complete) == [
        "pets",
        "adoption_applications",
        "adoption_applications",
    ]
    assert lock_order(withdraw) == ["pets", "adoption_applications"]
    assert lock_order(archive) == ["pets", "adoption_applications"]


def test_database_backstop_for_approvals_is_translated_and_rolled_back(
    api, db, make_adopter, shelter, pet_id
):
    approved_elsewhere = make_adopter()
    db.execute(
        insert(adoption_applications).values(
            pet_id=pet_id,
            applicant_id=approved_elsewhere,
            housing_type="house",
            status="approved",
            decided_at=text("now()"),
        )
    )
    db.commit()
    application = apply(api, make_adopter(), pet_id).json()["id"]

    response = decide(api, shelter, application, "approve")

    assert (response.status_code, response.json()) == (
        409,
        {"detail": "This pet already has an approved application"},
    )
    assert pet_status(api, shelter, pet_id) == "available"
    api.login(shelter)
    statuses = {
        item["id"]: item["status"]
        for item in api.get("/shelter/applications", params={"pet_id": pet_id}).json()[
            "items"
        ]
    }
    assert statuses[application] == "pending"
