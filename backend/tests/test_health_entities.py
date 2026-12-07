import uuid
from datetime import date
from decimal import Decimal

import pytest

from app.domain.entities.health import HealthCheckup, Vaccination
from app.domain.exceptions import InvalidHealthRecordError

JAN_10 = date(2026, 1, 10)
JAN_9 = date(2026, 1, 9)
JUL_10 = date(2026, 7, 10)

DUE_MESSAGE = "next_due_on cannot be before administered_on"
CHECKUP_MESSAGE = "next_checkup_date cannot be before checkup_date"


def make_vaccination(**overrides) -> Vaccination:
    fields = {
        "pet_id": uuid.uuid4(),
        "vaccine_name": "Rabies",
        "administered_on": JAN_10,
        "next_due_on": JUL_10,
        "administered_by": "Dr Khan",
    }
    return Vaccination(**(fields | overrides))


def make_checkup(**overrides) -> HealthCheckup:
    fields = {
        "pet_id": uuid.uuid4(),
        "checkup_date": JAN_10,
        "vet_name": "Dr Khan",
        "weight_kg": Decimal("12.50"),
        "next_checkup_date": JUL_10,
    }
    return HealthCheckup(**(fields | overrides))


def assert_invalid(error: pytest.ExceptionInfo, field: str, message: str) -> None:
    assert error.value.field == field
    assert error.value.message == message


@pytest.mark.parametrize("next_due_on", [None, JAN_10, JUL_10])
def test_vaccination_accepts_valid_dates_without_an_id(next_due_on):
    vaccination = make_vaccination(next_due_on=next_due_on)

    assert vaccination.next_due_on == next_due_on
    assert "Rabies" in repr(vaccination)


def test_vaccination_rejects_due_date_before_administration():
    with pytest.raises(InvalidHealthRecordError) as error:
        make_vaccination(next_due_on=JAN_9)

    assert_invalid(error, "next_due_on", DUE_MESSAGE)


def test_vaccination_change_applies_only_given_fields_including_none():
    vaccination = make_vaccination()

    vaccination.change({"vaccine_name": "Distemper", "next_due_on": None})

    assert vaccination.vaccine_name == "Distemper"
    assert vaccination.next_due_on is None
    assert vaccination.administered_by == "Dr Khan"


def test_vaccination_change_checks_merged_dates_and_leaves_record_unchanged():
    vaccination = make_vaccination(next_due_on=date(2026, 2, 1))

    with pytest.raises(InvalidHealthRecordError) as error:
        vaccination.change({"vaccine_name": "Distemper", "administered_on": JUL_10})

    assert_invalid(error, "next_due_on", DUE_MESSAGE)
    assert vaccination.vaccine_name == "Rabies"
    assert vaccination.administered_on == JAN_10


@pytest.mark.parametrize("field", ["pet_id", "id", "created_at"])
def test_vaccination_change_rejects_fields_outside_the_allowlist(field):
    vaccination = make_vaccination()
    pet_id = vaccination.pet_id

    with pytest.raises(ValueError, match=field):
        vaccination.change({"vaccine_name": "Distemper", field: uuid.uuid4()})

    assert vaccination.vaccine_name == "Rabies"
    assert vaccination.pet_id == pet_id


@pytest.mark.parametrize("next_checkup_date", [None, JAN_10, JUL_10])
def test_checkup_accepts_valid_dates_without_an_id(next_checkup_date):
    checkup = make_checkup(next_checkup_date=next_checkup_date)

    assert checkup.next_checkup_date == next_checkup_date
    assert "Dr Khan" in repr(checkup)


def test_checkup_rejects_next_checkup_before_checkup():
    with pytest.raises(InvalidHealthRecordError) as error:
        make_checkup(next_checkup_date=JAN_9)

    assert_invalid(error, "next_checkup_date", CHECKUP_MESSAGE)


def test_checkup_change_applies_only_given_fields_including_none():
    checkup = make_checkup()

    checkup.change({"weight_kg": None, "vet_notes": "Healthy"})

    assert checkup.weight_kg is None
    assert checkup.vet_notes == "Healthy"
    assert checkup.vet_name == "Dr Khan"


def test_checkup_change_checks_merged_dates_and_leaves_record_unchanged():
    checkup = make_checkup()

    with pytest.raises(InvalidHealthRecordError) as error:
        checkup.change({"vet_notes": "Changed", "next_checkup_date": JAN_9})

    assert_invalid(error, "next_checkup_date", CHECKUP_MESSAGE)
    assert checkup.vet_notes is None
    assert checkup.next_checkup_date == JUL_10


@pytest.mark.parametrize("field", ["pet_id", "id", "created_at"])
def test_checkup_change_rejects_fields_outside_the_allowlist(field):
    checkup = make_checkup()

    with pytest.raises(ValueError, match=field):
        checkup.change({"vet_notes": "Changed", field: uuid.uuid4()})

    assert checkup.vet_notes is None
