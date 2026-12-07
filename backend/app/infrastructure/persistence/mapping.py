from functools import cache

from sqlalchemy.orm import registry, relationship

from app.domain.entities.adoption_application import AdoptionApplication
from app.domain.entities.health import HealthCheckup, Vaccination
from app.domain.entities.pet import Pet
from app.domain.entities.user import Shelter, User
from app.infrastructure.persistence.tables import (
    adoption_applications,
    health_checkups,
    pets,
    shelters,
    users,
    vaccinations,
)

mapper_registry = registry()


@cache
def start_mappers() -> None:
    mapper_registry.map_imperatively(Shelter, shelters, eager_defaults=True)
    mapper_registry.map_imperatively(
        User,
        users,
        eager_defaults=True,
        properties={"shelter": relationship(Shelter, uselist=False)},
    )
    mapper_registry.map_imperatively(Vaccination, vaccinations, eager_defaults=True)
    mapper_registry.map_imperatively(
        HealthCheckup, health_checkups, eager_defaults=True
    )
    mapper_registry.map_imperatively(
        Pet,
        pets,
        eager_defaults=True,
        properties={
            "vaccinations": relationship(
                Vaccination,
                cascade="all, delete-orphan",
                passive_deletes=True,
                order_by=vaccinations.c.administered_on.desc(),
            ),
            "health_checkups": relationship(
                HealthCheckup,
                cascade="all, delete-orphan",
                passive_deletes=True,
                order_by=health_checkups.c.checkup_date.desc(),
            ),
        },
    )
    mapper_registry.map_imperatively(
        AdoptionApplication,
        adoption_applications,
        eager_defaults=True,
        properties={
            "pet": relationship(Pet),
            "applicant": relationship(User),
        },
    )
