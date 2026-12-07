import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]

SCRIPT = """
import sys
import uuid
from datetime import date

from app.domain.entities.health import Vaccination
from app.domain.entities.pet import Pet
from app.domain.entities.user import Shelter, User
from app.domain.enums.pets import PetSex, PetSize, PetStatus, Species
from app.domain.enums.users import UserRole
from app.domain.exceptions import InvalidHealthRecordError, PetNotEditableError

pet = Pet(
    shelter_id=uuid.uuid4(),
    name="Biscuit",
    species=Species.DOG,
    sex=PetSex.MALE,
    size=PetSize.MEDIUM,
)
pet.update_details({"name": "Biscuit II"})
pet.ensure_health_records_editable()
pet.archive()
assert (pet.name, pet.status) == ("Biscuit II", PetStatus.ARCHIVED)
try:
    pet.update_details({"name": "Locked"})
except PetNotEditableError:
    pass
else:
    raise AssertionError("archived pet was editable")

vaccination = Vaccination(
    pet_id=uuid.uuid4(), vaccine_name="Rabies", administered_on=date(2026, 1, 10)
)
vaccination.change({"next_due_on": date(2026, 7, 10)})
try:
    vaccination.change({"next_due_on": date(2026, 1, 1)})
except InvalidHealthRecordError:
    pass
else:
    raise AssertionError("invalid dates were accepted")
assert vaccination.next_due_on == date(2026, 7, 10)

User(
    id=uuid.uuid4(),
    email="paws@example.test",
    display_name="Happy Paws",
    role=UserRole.SHELTER,
    shelter=Shelter(city="Lahore"),
)

assert "sqlalchemy" not in sys.modules, "the domain imported SQLAlchemy"
assert not hasattr(Pet, "_sa_class_manager"), "Pet was mapped"
"""


def test_domain_runs_without_sqlalchemy_or_mapper_initialisation():
    result = subprocess.run(
        [sys.executable, "-c", SCRIPT],
        cwd=BACKEND,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
