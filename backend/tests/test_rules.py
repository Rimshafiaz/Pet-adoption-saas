from datetime import date

import pytest

from app.domain.enums.pets import PetStatus
from app.rules import health as health_rules
from app.rules import pets as pet_rules


@pytest.mark.parametrize(
    ("status", "editable", "archivable"),
    [
        (PetStatus.AVAILABLE, True, True),
        (PetStatus.RESERVED, True, False),
        (PetStatus.ADOPTED, False, False),
        (PetStatus.ARCHIVED, False, False),
    ],
)
def test_pet_status_rules(status, editable, archivable):
    assert pet_rules.can_edit(status) is editable
    assert pet_rules.can_archive(status) is archivable


@pytest.mark.parametrize(
    ("administered_on", "next_due_on", "problem"),
    [
        (date(2026, 1, 10), None, None),
        (date(2026, 1, 10), date(2026, 1, 10), None),
        (date(2026, 1, 10), date(2027, 1, 10), None),
        (
            date(2026, 1, 10),
            date(2026, 1, 9),
            ("next_due_on", "next_due_on cannot be before administered_on"),
        ),
    ],
)
def test_vaccination_date_problem(administered_on, next_due_on, problem):
    assert (
        health_rules.vaccination_date_problem(administered_on, next_due_on) == problem
    )


@pytest.mark.parametrize(
    ("checkup_date", "next_checkup_date", "problem"),
    [
        (date(2026, 3, 1), None, None),
        (date(2026, 3, 1), date(2026, 3, 1), None),
        (date(2026, 3, 1), date(2026, 9, 1), None),
        (
            date(2026, 3, 1),
            date(2026, 2, 28),
            ("next_checkup_date", "next_checkup_date cannot be before checkup_date"),
        ),
    ],
)
def test_checkup_date_problem(checkup_date, next_checkup_date, problem):
    assert health_rules.checkup_date_problem(checkup_date, next_checkup_date) == problem
