from datetime import date


def vaccination_date_problem(
    administered_on: date, next_due_on: date | None
) -> tuple[str, str] | None:
    if next_due_on is not None and next_due_on < administered_on:
        return "next_due_on", "next_due_on cannot be before administered_on"
    return None


def checkup_date_problem(
    checkup_date: date, next_checkup_date: date | None
) -> tuple[str, str] | None:
    if next_checkup_date is not None and next_checkup_date < checkup_date:
        return "next_checkup_date", "next_checkup_date cannot be before checkup_date"
    return None
