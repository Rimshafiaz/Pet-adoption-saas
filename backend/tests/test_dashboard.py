import uuid
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import event, insert, select, text
from sqlalchemy.orm import Session

from app.api.dependencies import (
    get_adoption_service,
    get_dashboard_service,
    get_pet_service,
)
from app.application.schemas.adoption_application import AdoptionApplicationCreate
from app.application.schemas.dashboard import (
    ApplicationStatusCounts,
    PetStatusCounts,
)
from app.application.schemas.pet import PetCreate
from app.infrastructure.persistence.tables import (
    adoption_applications,
    health_checkups,
    pets,
    vaccinations,
)

AS_OF = date(2026, 6, 15)
FORM = AdoptionApplicationCreate(housing_type="house")


def days(offset: int) -> date:
    return AS_OF + timedelta(days=offset)


def dashboard(db: Session, shelter_id: uuid.UUID):
    return get_dashboard_service(db).get(shelter_id, as_of=AS_OF)


def new_pet(db: Session, shelter_id: uuid.UUID, name: str) -> uuid.UUID:
    return (
        get_pet_service(db)
        .create(
            shelter_id,
            PetCreate(name=name, species="dog", sex="male", size="small"),
        )
        .id
    )


def set_status(db: Session, pet_id: uuid.UUID, status: str) -> None:
    adopted_at = "now()" if status == "adopted" else "NULL"
    db.execute(
        text(f"UPDATE pets SET status = :s, adopted_at = {adopted_at} WHERE id = :id"),
        {"s": status, "id": pet_id},
    )


def checkup(db, pet_id, checkup_date, next_checkup_date, **columns) -> None:
    db.execute(
        insert(health_checkups).values(
            pet_id=pet_id,
            checkup_date=checkup_date,
            next_checkup_date=next_checkup_date,
            **columns,
        )
    )


def vaccination(db, pet_id, name, administered_on, next_due_on, **columns) -> None:
    db.execute(
        insert(vaccinations).values(
            pet_id=pet_id,
            vaccine_name=name,
            administered_on=administered_on,
            next_due_on=next_due_on,
            **columns,
        )
    )


def recorded_at(hour: int) -> datetime:
    return datetime(2026, 3, 1, hour, tzinfo=UTC)


def ordered_ids() -> tuple[uuid.UUID, uuid.UUID]:
    prefix = uuid.uuid4().int & ~0xF
    return uuid.UUID(int=prefix), uuid.UUID(int=prefix | 0xF)


def ascending_ids(count: int) -> list[uuid.UUID]:
    prefix = uuid.uuid4().int & ~0xF
    return [uuid.UUID(int=prefix | index) for index in range(1, count + 1)]


def pet_with_id(
    db: Session, shelter_id: uuid.UUID, name: str, pet_id: uuid.UUID
) -> uuid.UUID:
    db.execute(
        insert(pets).values(
            id=pet_id,
            shelter_id=shelter_id,
            name=name,
            species="dog",
            sex="male",
            size="small",
        )
    )
    return pet_id


def test_counts_cover_every_status_and_keep_archived_history(
    db, make_shelter, make_adopter
):
    shelter = make_shelter()
    adopters = iter([make_adopter() for _ in range(7)])
    adoption = get_adoption_service(db)
    first_home, second_home, reserved, available, archived = (
        new_pet(db, shelter, name)
        for name in ("Home 1", "Home 2", "Reserved", "Open", "Gone")
    )

    for pet_id in (first_home, second_home):
        winner = adoption.submit(next(adopters), pet_id, FORM)
        adoption.approve(shelter, winner.id, None)
        adoption.complete_adoption(shelter, pet_id)
    outbid = adoption.submit(next(adopters), reserved, FORM)
    adoption.approve(shelter, adoption.submit(next(adopters), reserved, FORM).id, None)
    adoption.reject(shelter, outbid.id, None)
    adoption.submit(next(adopters), available, FORM)
    leaving = next(adopters)
    adoption.withdraw(leaving, adoption.submit(leaving, available, FORM).id)
    adoption.submit(next(adopters), archived, FORM)
    get_pet_service(db).archive(shelter, archived)

    result = dashboard(db, shelter)

    assert result.pets == PetStatusCounts(
        available=1, reserved=1, adopted=2, archived=1
    )
    assert result.applications == ApplicationStatusCounts(
        pending=1, approved=1, adopted=2, rejected=2, withdrawn=1
    )
    assert sum(result.applications.model_dump().values()) == 7


def test_every_adopted_pet_has_exactly_one_approved_application_from_its_adopter(
    db, make_shelter, make_adopter
):
    shelter = make_shelter()
    adoption = get_adoption_service(db)
    for name in ("One", "Two"):
        pet_id = new_pet(db, shelter, name)
        chosen = adoption.submit(make_adopter(), pet_id, FORM)
        adoption.submit(make_adopter(), pet_id, FORM)
        adoption.approve(shelter, chosen.id, None)
        adoption.complete_adoption(shelter, pet_id)

    adopted = db.execute(
        select(pets.c.id, pets.c.adopter_id).where(
            pets.c.shelter_id == shelter, pets.c.status == "adopted"
        )
    ).all()

    assert len(adopted) == 2
    for pet_id, adopter_id in adopted:
        approved_applicants = db.scalars(
            select(adoption_applications.c.applicant_id).where(
                adoption_applications.c.pet_id == pet_id,
                adoption_applications.c.status == "approved",
            )
        ).all()
        assert approved_applicants == [adopter_id]
    assert dashboard(db, shelter).applications.adopted == 2


def test_upcoming_checkups_use_only_each_pets_latest_checkup(db, make_shelter):
    shelter = make_shelter()
    superseded, cleared, overdue, edge, beyond, reserved, adopted, archived = (
        new_pet(db, shelter, name)
        for name in (
            "Later",
            "Cleared",
            "Late",
            "Edge",
            "Beyond",
            "Held",
            "Home",
            "Gone",
        )
    )
    checkup(db, superseded, date(2026, 1, 10), days(5))
    checkup(db, superseded, date(2026, 3, 1), days(60))
    checkup(db, cleared, date(2026, 1, 10), days(5))
    checkup(db, cleared, date(2026, 3, 1), None)
    checkup(db, overdue, date(2026, 2, 1), days(-3))
    checkup(db, edge, date(2026, 2, 1), days(30))
    checkup(db, beyond, date(2026, 2, 1), days(31))
    checkup(db, reserved, date(2026, 2, 1), days(1))
    for pet_id in (adopted, archived):
        checkup(db, pet_id, date(2026, 2, 1), days(1))
    set_status(db, reserved, "reserved")
    set_status(db, adopted, "adopted")
    set_status(db, archived, "archived")

    alerts = dashboard(db, shelter).upcoming_checkups

    assert [
        (a.pet_name, a.pet_status, a.last_checkup_date, a.next_checkup_date, a.overdue)
        for a in alerts
    ] == [
        ("Late", "available", date(2026, 2, 1), days(-3), True),
        ("Held", "reserved", date(2026, 2, 1), days(1), False),
        ("Edge", "available", date(2026, 2, 1), days(30), False),
    ]


def test_overdue_vaccinations_use_the_latest_record_of_each_vaccine(db, make_shelter):
    shelter = make_shelter()
    renewed, cleared, late, due_today, adopted = (
        new_pet(db, shelter, name)
        for name in ("Renewed", "Cleared", "Late", "Today", "Home")
    )
    vaccination(db, renewed, "Rabies", date(2025, 1, 1), days(-10))
    vaccination(db, renewed, "Rabies", date(2026, 1, 1), days(300))
    vaccination(db, cleared, "Rabies", date(2025, 1, 1), days(-10))
    vaccination(db, cleared, "  rabies ", date(2026, 1, 1), None)
    vaccination(db, late, "DHPPi", date(2025, 6, 1), days(-1))
    vaccination(db, late, "Lepto", date(2025, 6, 1), days(-20))
    vaccination(db, late, "Rabies", date(2026, 1, 1), days(100))
    vaccination(db, due_today, "Rabies", date(2025, 6, 15), AS_OF)
    vaccination(db, adopted, "Rabies", date(2025, 1, 1), days(-5))
    set_status(db, adopted, "adopted")

    alerts = dashboard(db, shelter).overdue_vaccinations

    assert [(a.pet_name, a.vaccine_name, a.next_due_on) for a in alerts] == [
        ("Late", "Lepto", days(-20)),
        ("Late", "DHPPi", days(-1)),
    ]


def test_checkups_on_the_same_date_are_ordered_by_creation_then_id(db, make_shelter):
    shelter = make_shelter()
    cleared_later, renewed_later, higher_id = (
        new_pet(db, shelter, name) for name in ("Cleared", "Renewed", "Tied")
    )
    same_day = date(2026, 3, 1)
    checkup(db, cleared_later, same_day, days(5), created_at=recorded_at(9))
    checkup(db, cleared_later, same_day, None, created_at=recorded_at(10))
    checkup(db, renewed_later, same_day, None, created_at=recorded_at(9))
    checkup(db, renewed_later, same_day, days(5), created_at=recorded_at(10))
    low, high = ordered_ids()
    checkup(db, higher_id, same_day, None, id=low, created_at=recorded_at(9))
    checkup(db, higher_id, same_day, days(7), id=high, created_at=recorded_at(9))

    alerts = dashboard(db, shelter).upcoming_checkups

    assert [(a.pet_name, a.next_checkup_date) for a in alerts] == [
        ("Renewed", days(5)),
        ("Tied", days(7)),
    ]


def test_vaccinations_on_the_same_date_are_ordered_by_creation_then_id(
    db, make_shelter
):
    shelter = make_shelter()
    renewed_later, overdue_later, higher_id = (
        new_pet(db, shelter, name) for name in ("Renewed", "Lapsed", "Tied")
    )
    same_day = date(2026, 1, 1)
    vaccination(
        db, renewed_later, "Rabies", same_day, days(-5), created_at=recorded_at(9)
    )
    vaccination(
        db, renewed_later, "Rabies", same_day, days(100), created_at=recorded_at(10)
    )
    vaccination(
        db, overdue_later, "Rabies", same_day, days(100), created_at=recorded_at(9)
    )
    vaccination(
        db, overdue_later, "Rabies", same_day, days(-2), created_at=recorded_at(10)
    )
    low, high = ordered_ids()
    vaccination(
        db, higher_id, "Rabies", same_day, days(100), id=low, created_at=recorded_at(9)
    )
    vaccination(
        db, higher_id, "Rabies", same_day, days(-1), id=high, created_at=recorded_at(9)
    )

    alerts = dashboard(db, shelter).overdue_vaccinations

    assert [(a.pet_name, a.next_due_on) for a in alerts] == [
        ("Lapsed", days(-2)),
        ("Tied", days(-1)),
    ]


def test_checkup_due_on_the_dashboard_date_is_upcoming_but_not_overdue(
    db, make_shelter
):
    shelter = make_shelter()
    due_today, due_yesterday = (
        new_pet(db, shelter, name) for name in ("Today", "Yesterday")
    )
    checkup(db, due_today, date(2026, 2, 1), AS_OF)
    checkup(db, due_yesterday, date(2026, 2, 1), days(-1))

    alerts = dashboard(db, shelter).upcoming_checkups

    assert [(a.pet_name, a.next_checkup_date, a.overdue) for a in alerts] == [
        ("Yesterday", days(-1), True),
        ("Today", AS_OF, False),
    ]


def test_overdue_vaccinations_only_cover_pets_still_in_care(db, make_shelter):
    shelter = make_shelter()
    available, reserved, adopted, archived = (
        new_pet(db, shelter, name) for name in ("Open", "Held", "Home", "Gone")
    )
    for offset, pet_id in enumerate((available, reserved, adopted, archived)):
        vaccination(db, pet_id, "Rabies", date(2025, 1, 1), days(-4 + offset))
    set_status(db, reserved, "reserved")
    set_status(db, adopted, "adopted")
    set_status(db, archived, "archived")

    alerts = dashboard(db, shelter).overdue_vaccinations

    assert [(a.pet_name, a.next_due_on) for a in alerts] == [
        ("Open", days(-4)),
        ("Held", days(-3)),
    ]


def pets_named_against_id_order(
    db: Session, shelter_id: uuid.UUID
) -> list[tuple[str, uuid.UUID]]:
    tied_low, tied_high, bravo, alpha = ascending_ids(4)
    pet_with_id(db, shelter_id, "Charlie", tied_high)
    pet_with_id(db, shelter_id, "Alpha", alpha)
    pet_with_id(db, shelter_id, "Charlie", tied_low)
    pet_with_id(db, shelter_id, "Bravo", bravo)
    return [
        ("Alpha", alpha),
        ("Bravo", bravo),
        ("Charlie", tied_low),
        ("Charlie", tied_high),
    ]


def test_checkups_due_on_the_same_day_are_ordered_by_pet_name_then_id(db, make_shelter):
    shelter = make_shelter()
    expected = pets_named_against_id_order(db, shelter)
    for _, pet_id in expected:
        checkup(db, pet_id, date(2026, 2, 1), days(2))

    alerts = dashboard(db, shelter).upcoming_checkups

    assert [(a.pet_name, a.pet_id) for a in alerts] == expected


def test_vaccinations_due_on_the_same_day_are_ordered_by_pet_name_then_id(
    db, make_shelter
):
    shelter = make_shelter()
    expected = pets_named_against_id_order(db, shelter)
    for _, pet_id in expected:
        vaccination(db, pet_id, "Rabies", date(2025, 1, 1), days(-2))

    alerts = dashboard(db, shelter).overdue_vaccinations

    assert [(a.pet_name, a.pet_id) for a in alerts] == expected


def test_alert_lists_are_capped_at_twenty_most_urgent_first(db, make_shelter):
    shelter = make_shelter()
    pet_ids = [new_pet(db, shelter, f"Pet {index:02}") for index in range(25)]
    for index, pet_id in enumerate(pet_ids):
        checkup(db, pet_id, date(2026, 1, 1), days(index - 5))
        vaccination(db, pet_id, "Rabies", date(2025, 1, 1), days(-25 + index))

    result = dashboard(db, shelter)

    assert [a.next_checkup_date for a in result.upcoming_checkups] == [
        days(index - 5) for index in range(20)
    ]
    assert [a.next_due_on for a in result.overdue_vaccinations] == [
        days(-25 + index) for index in range(20)
    ]


def test_every_section_is_isolated_between_shelters(db, make_shelter, make_adopter):
    sections = {}
    for name in ("A", "B"):
        shelter = make_shelter(f"Shelter {name}")
        adopter = make_adopter(f"Adopter {name}")
        pet_id = new_pet(db, shelter, f"Pet {name}")
        get_adoption_service(db).submit(adopter, pet_id, FORM)
        checkup(db, pet_id, date(2026, 1, 1), days(3))
        vaccination(db, pet_id, "Rabies", date(2025, 1, 1), days(-3))
        sections[name] = (shelter, adopter, pet_id)

    for name, (shelter, adopter, pet_id) in sections.items():
        result = dashboard(db, shelter)
        assert result.pets == PetStatusCounts(available=1)
        assert result.applications == ApplicationStatusCounts(pending=1)
        assert [a.pet.id for a in result.recent_applications] == [pet_id]
        assert [a.applicant.id for a in result.recent_applications] == [adopter]
        assert [a.pet_id for a in result.upcoming_checkups] == [pet_id]
        assert [a.pet_id for a in result.overdue_vaccinations] == [pet_id]


def test_recent_applications_are_the_newest_five_in_a_deterministic_order(
    db, make_shelter, make_adopter
):
    shelter = make_shelter()
    pet_ids = [new_pet(db, shelter, f"Pet {index}") for index in range(3)]
    for index in range(7):
        get_adoption_service(db).submit(make_adopter(), pet_ids[index % 3], FORM)

    expected = db.scalars(
        select(adoption_applications.c.id)
        .join(pets, pets.c.id == adoption_applications.c.pet_id)
        .where(pets.c.shelter_id == shelter)
        .order_by(
            adoption_applications.c.created_at.desc(),
            adoption_applications.c.id.desc(),
        )
        .limit(5)
    ).all()

    first = [a.id for a in dashboard(db, shelter).recent_applications]
    second = [a.id for a in dashboard(db, shelter).recent_applications]
    assert first == second == list(expected)


def test_dashboard_runs_eight_queries(db, make_shelter, make_adopter):
    shelter = make_shelter()
    pet_id = new_pet(db, shelter, "Counted")
    get_adoption_service(db).submit(make_adopter(), pet_id, FORM)
    checkup(db, pet_id, date(2026, 1, 1), days(3))
    statements: list[str] = []

    def record(conn, cursor, statement, *args) -> None:
        if not statement.startswith(("SAVEPOINT", "RELEASE")):
            statements.append(statement)

    db.expire_all()
    event.listen(db.get_bind(), "before_cursor_execute", record)
    try:
        dashboard(db, shelter)
    finally:
        event.remove(db.get_bind(), "before_cursor_execute", record)

    assert len(statements) == 8, statements


EMPTY_DASHBOARD = {
    "pets": {"available": 0, "reserved": 0, "adopted": 0, "archived": 0},
    "applications": {
        "pending": 0,
        "approved": 0,
        "adopted": 0,
        "rejected": 0,
        "withdrawn": 0,
    },
    "recent_applications": [],
    "upcoming_checkups": [],
    "overdue_vaccinations": [],
}


def test_dashboard_endpoint_requires_a_shelter(api, make_shelter, make_adopter):
    api.login(make_shelter())
    assert api.get("/shelter/dashboard").json() == EMPTY_DASHBOARD

    api.login(make_adopter())
    forbidden = api.get("/shelter/dashboard")
    assert (forbidden.status_code, forbidden.json()) == (
        403,
        {"detail": "Insufficient permissions"},
    )
    api.login(None)
    assert api.get("/shelter/dashboard").status_code == 401


def test_dashboard_endpoint_returns_shelter_view_of_recent_applications(
    api, db, make_shelter, make_adopter
):
    shelter, adopter = make_shelter(), make_adopter("Ali")
    pet_id = new_pet(db, shelter, "Bella")
    get_adoption_service(db).submit(adopter, pet_id, FORM)

    api.login(shelter)
    body = api.get("/shelter/dashboard").json()

    assert body["applications"]["pending"] == 1
    assert body["pets"]["available"] == 1
    [recent] = body["recent_applications"]
    assert recent["applicant"] == {
        "id": str(adopter),
        "display_name": "Ali",
        "email": f"{adopter}@example.test",
    }
    assert recent["pet"]["id"] == str(pet_id)
    assert "shelter_notes" in recent


def test_dashboard_endpoint_shows_each_shelter_only_its_own_data(
    api, db, make_shelter, make_adopter
):
    shelter_a, shelter_b = make_shelter("Shelter A"), make_shelter("Shelter B")
    adopters = [make_adopter(f"Adopter {n}") for n in range(3)]
    a_pets = [new_pet(db, shelter_a, name) for name in ("Ada", "Alf")]
    b_pet = new_pet(db, shelter_b, "Bo")
    get_adoption_service(db).submit(adopters[0], a_pets[0], FORM)
    get_adoption_service(db).submit(adopters[1], b_pet, FORM)
    get_adoption_service(db).submit(adopters[2], b_pet, FORM)
    checkup(db, a_pets[0], date(2026, 1, 1), days(3))
    vaccination(db, a_pets[1], "Rabies", date(2025, 1, 1), days(-3))

    api.login(shelter_a)
    a = api.get("/shelter/dashboard").json()
    api.login(shelter_b)
    b = api.get("/shelter/dashboard").json()

    assert (a["pets"]["available"], a["applications"]["pending"]) == (2, 1)
    assert [r["pet"]["id"] for r in a["recent_applications"]] == [str(a_pets[0])]
    assert [c["pet_id"] for c in a["upcoming_checkups"]] == [str(a_pets[0])]
    assert [v["pet_id"] for v in a["overdue_vaccinations"]] == [str(a_pets[1])]

    assert (b["pets"]["available"], b["applications"]["pending"]) == (1, 2)
    assert {r["pet"]["id"] for r in b["recent_applications"]} == {str(b_pet)}
    assert {r["applicant"]["id"] for r in b["recent_applications"]} == {
        str(adopters[1]),
        str(adopters[2]),
    }
    assert (b["upcoming_checkups"], b["overdue_vaccinations"]) == ([], [])
