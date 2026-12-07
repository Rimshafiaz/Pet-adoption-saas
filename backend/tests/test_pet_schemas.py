import pytest
from pydantic import ValidationError

from app.application.schemas.pet import PetCreate, PetListParams, PetUpdate
from app.domain.enums.pets import PetStatus, SpayNeuterStatus

VALID_PET = {"name": " Bella ", "species": "dog", "sex": "female", "size": "medium"}


def test_create_applies_defaults_and_trims():
    pet = PetCreate(**VALID_PET)
    assert pet.name == "Bella"
    assert pet.age_months is None
    assert pet.spay_neuter_status == SpayNeuterStatus.UNKNOWN


@pytest.mark.parametrize(
    "forbidden_field",
    [
        {"status": "adopted"},
        {"adopter_id": "00000000-0000-0000-0000-000000000000"},
        {"adopted_at": "2026-12-01T00:00:00Z"},
        {"shelter_id": "00000000-0000-0000-0000-000000000000"},
        {"id": "00000000-0000-0000-0000-000000000000"},
    ],
)
def test_workflow_and_identity_fields_are_rejected(forbidden_field: dict):
    with pytest.raises(ValidationError):
        PetCreate(**VALID_PET, **forbidden_field)
    with pytest.raises(ValidationError):
        PetUpdate(**forbidden_field)


@pytest.mark.parametrize(
    "invalid",
    [
        {"name": "   "},
        {"species": "dragon"},
        {"age_months": -1},
        {"age_months": 601},
        {"size": "huge"},
    ],
)
def test_create_rejects_invalid_values(invalid: dict):
    with pytest.raises(ValidationError):
        PetCreate(**{**VALID_PET, **invalid})


def test_update_only_contains_fields_that_were_sent():
    update = PetUpdate(age_months=None, temperament="Calm")
    assert update.model_dump(exclude_unset=True) == {
        "age_months": None,
        "temperament": "Calm",
    }


@pytest.mark.parametrize(
    "field", ["name", "species", "sex", "size", "spay_neuter_status"]
)
def test_update_rejects_null_for_required_columns(field: str):
    with pytest.raises(ValidationError):
        PetUpdate(**{field: None})


def test_list_params_default_to_available_pets():
    params = PetListParams()
    assert (params.status, params.limit, params.offset) == (PetStatus.AVAILABLE, 20, 0)


@pytest.mark.parametrize(
    "invalid",
    [
        {"status": "archived"},
        {"limit": 0},
        {"limit": 51},
        {"offset": -1},
        {"min_age_months": -1},
        {"max_age_months": 601},
        {"min_age_months": 24, "max_age_months": 12},
    ],
)
def test_list_params_reject_invalid_values(invalid: dict):
    with pytest.raises(ValidationError):
        PetListParams(**invalid)
