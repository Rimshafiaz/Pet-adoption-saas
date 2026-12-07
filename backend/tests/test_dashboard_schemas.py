import pytest
from pydantic import ValidationError

from app.application.schemas.dashboard import ApplicationStatusCounts, PetStatusCounts
from app.domain.enums.applications import ApplicationStatus
from app.domain.enums.pets import PetStatus


@pytest.mark.parametrize("model", [PetStatusCounts, ApplicationStatusCounts])
def test_unknown_status_counts_are_rejected_not_dropped(model):
    with pytest.raises(ValidationError, match="quarantined"):
        model(quarantined=3)


def test_count_fields_cover_every_status_exactly():
    assert set(PetStatusCounts.model_fields) == {s.value for s in PetStatus}
    assert set(ApplicationStatusCounts.model_fields) == (
        {s.value for s in ApplicationStatus} | {"adopted"}
    )
