import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.application.schemas.health import (
    CheckupCreate,
    CheckupUpdate,
    VaccinationCreate,
    VaccinationUpdate,
)
from app.application.schemas.pet import PetDetail

TODAY = date.today()
TOMORROW = TODAY + timedelta(days=1)


def test_vaccination_create_valid_and_trimmed():
    record = VaccinationCreate(
        vaccine_name=" Rabies ",
        administered_on=TODAY,
        next_due_on=TODAY + timedelta(days=365),
    )
    assert record.vaccine_name == "Rabies"


@pytest.mark.parametrize(
    "invalid",
    [
        {"vaccine_name": "  "},
        {"administered_on": TOMORROW},
        {"next_due_on": TODAY - timedelta(days=1)},
        {"administered_by": "x" * 121},
        {"pet_id": str(uuid.uuid4())},
    ],
)
def test_vaccination_create_rejects_invalid(invalid: dict):
    with pytest.raises(ValidationError):
        VaccinationCreate(
            **{"vaccine_name": "Rabies", "administered_on": TODAY, **invalid}
        )


def test_vaccination_update_is_partial_and_rejects_null_required():
    assert VaccinationUpdate(next_due_on=None).model_dump(exclude_unset=True) == {
        "next_due_on": None
    }
    with pytest.raises(ValidationError):
        VaccinationUpdate(vaccine_name=None)
    with pytest.raises(ValidationError):
        VaccinationUpdate(administered_on=TODAY, next_due_on=TODAY - timedelta(days=1))


def test_checkup_create_valid():
    record = CheckupCreate(
        checkup_date=TODAY, weight_kg="12.50", next_checkup_date=TODAY
    )
    assert record.weight_kg == Decimal("12.50")


@pytest.mark.parametrize(
    "invalid",
    [
        {"checkup_date": TOMORROW},
        {"next_checkup_date": TODAY - timedelta(days=1)},
        {"weight_kg": 0},
        {"weight_kg": "1000.00"},
        {"weight_kg": "1.234"},
        {"vet_notes": "x" * 5001},
    ],
)
def test_checkup_create_rejects_invalid(invalid: dict):
    with pytest.raises(ValidationError):
        CheckupCreate(**{"checkup_date": TODAY, **invalid})


def test_checkup_update_rejects_null_date():
    with pytest.raises(ValidationError):
        CheckupUpdate(checkup_date=None)


def pet_detail(checkups: list[dict]) -> PetDetail:
    now = datetime.now(UTC)
    return PetDetail(
        id=uuid.uuid4(),
        shelter_id=uuid.uuid4(),
        name="Bella",
        species="dog",
        breed=None,
        sex="female",
        age_months=None,
        size="medium",
        description=None,
        temperament=None,
        spay_neuter_status="yes",
        medical_conditions=None,
        status="available",
        primary_photo_url=None,
        created_at=now,
        updated_at=now,
        photos=[],
        vaccinations=[],
        health_checkups=[
            {
                "id": uuid.uuid4(),
                "vet_name": None,
                "weight_kg": None,
                "vet_notes": None,
                "created_at": now,
                **checkup,
            }
            for checkup in checkups
        ],
    )


def test_last_and_next_checkup_come_from_latest_checkup():
    detail = pet_detail(
        [
            {"checkup_date": date(2026, 3, 1), "next_checkup_date": date(2026, 9, 1)},
            {"checkup_date": date(2026, 11, 1), "next_checkup_date": date(2027, 5, 1)},
            {"checkup_date": date(2026, 6, 1), "next_checkup_date": None},
        ]
    )
    assert detail.last_checkup_date == date(2026, 11, 1)
    assert detail.next_checkup_date == date(2027, 5, 1)
    dumped = detail.model_dump()
    assert dumped["last_checkup_date"] == date(2026, 11, 1)
    assert dumped["next_checkup_date"] == date(2027, 5, 1)


def test_no_checkups_means_no_derived_dates():
    detail = pet_detail([])
    assert (detail.last_checkup_date, detail.next_checkup_date) == (None, None)
