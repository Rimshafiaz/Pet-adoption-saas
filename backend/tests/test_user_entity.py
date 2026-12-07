import uuid

import pytest

from app.domain.entities.user import Shelter, User
from app.domain.enums.users import UserRole


def make_user(role: UserRole, shelter: Shelter | None) -> User:
    return User(
        id=uuid.uuid4(),
        email="person@example.test",
        display_name="Happy Paws",
        role=role,
        shelter=shelter,
    )


def test_shelter_account_with_profile_is_valid():
    profile = Shelter(city="Lahore", phone="0300 0000000")

    user = make_user(UserRole.SHELTER, profile)

    assert user.shelter is profile
    assert "Happy Paws" in repr(user)
    assert "Lahore" in repr(profile)


def test_adopter_account_without_profile_is_valid():
    user = make_user(UserRole.ADOPTER, None)

    assert user.shelter is None


@pytest.mark.parametrize(
    ("role", "shelter"),
    [
        (UserRole.SHELTER, None),
        (UserRole.ADOPTER, Shelter(city="Lahore")),
    ],
)
def test_shelter_profile_must_match_role(role, shelter):
    with pytest.raises(ValueError, match="shelter profile"):
        make_user(role, shelter)
