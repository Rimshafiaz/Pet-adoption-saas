from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    Text,
    Uuid,
    func,
    text,
)

from app.domain.enums.applications import ApplicationStatus, HousingType
from app.domain.enums.pets import PetSex, PetSize, PetStatus, SpayNeuterStatus, Species
from app.domain.enums.users import UserRole

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

metadata = MetaData(naming_convention=NAMING_CONVENTION)


def enum_column_type(enum_cls: type[StrEnum], name: str) -> Enum:
    return Enum(
        enum_cls,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=20,
        values_callable=lambda members: [member.value for member in members],
    )


auth_users = Table(
    "users",
    metadata,
    Column("id", Uuid, primary_key=True),
    schema="auth",
)

users = Table(
    "users",
    metadata,
    Column(
        "id",
        Uuid,
        ForeignKey("auth.users.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column("email", String(320), nullable=False, unique=True),
    Column("display_name", String(120), nullable=False),
    Column("role", enum_column_type(UserRole, "user_role"), nullable=False),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
)

shelters = Table(
    "shelters",
    metadata,
    Column(
        "user_id",
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column("city", String(80), nullable=False),
    Column("phone", String(30)),
    Column("description", Text),
    Column("address", String(200)),
    Column("contact_email", String(254)),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
)

pets = Table(
    "pets",
    metadata,
    Column("id", Uuid, primary_key=True, server_default=text("gen_random_uuid()")),
    Column(
        "shelter_id",
        Uuid,
        ForeignKey("shelters.user_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    ),
    Column("name", String(80), nullable=False),
    Column("species", enum_column_type(Species, "species"), nullable=False),
    Column("breed", String(80)),
    Column("sex", enum_column_type(PetSex, "sex"), nullable=False),
    Column("age_months", Integer),
    Column("size", enum_column_type(PetSize, "size"), nullable=False),
    Column("description", Text),
    Column("temperament", Text),
    Column(
        "spay_neuter_status",
        enum_column_type(SpayNeuterStatus, "spay_neuter_status"),
        nullable=False,
        server_default=SpayNeuterStatus.UNKNOWN.value,
    ),
    Column("medical_conditions", Text),
    Column(
        "status",
        enum_column_type(PetStatus, "pet_status"),
        nullable=False,
        server_default=PetStatus.AVAILABLE.value,
    ),
    Column(
        "adopter_id",
        Uuid,
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
    ),
    Column("adopted_at", DateTime(timezone=True)),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
    Column(
        "updated_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    ),
    CheckConstraint("age_months >= 0", name="age_months_non_negative"),
    CheckConstraint(
        "status = 'adopted' OR (adopter_id IS NULL AND adopted_at IS NULL)",
        name="adoption_fields_only_when_adopted",
    ),
    CheckConstraint(
        "status <> 'adopted' OR adopted_at IS NOT NULL",
        name="adopted_requires_adopted_at",
    ),
    Index("ix_pets_status_species", "status", "species"),
)

pet_photos = Table(
    "pet_photos",
    metadata,
    Column("id", Uuid, primary_key=True, server_default=text("gen_random_uuid()")),
    Column(
        "pet_id",
        Uuid,
        ForeignKey("pets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("url", String(500), nullable=False),
    Column("cloudinary_public_id", String(255), nullable=False),
    Column("is_primary", Boolean, nullable=False, server_default=text("false")),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
    Index(
        "uq_pet_photos_one_primary_per_pet",
        "pet_id",
        unique=True,
        postgresql_where=text("is_primary"),
    ),
)

vaccinations = Table(
    "vaccinations",
    metadata,
    Column("id", Uuid, primary_key=True, server_default=text("gen_random_uuid()")),
    Column(
        "pet_id",
        Uuid,
        ForeignKey("pets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("vaccine_name", String(120), nullable=False),
    Column("administered_on", Date, nullable=False),
    Column("next_due_on", Date),
    Column("administered_by", String(120)),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
    CheckConstraint(
        "next_due_on IS NULL OR next_due_on >= administered_on",
        name="next_due_after_administered",
    ),
)

health_checkups = Table(
    "health_checkups",
    metadata,
    Column("id", Uuid, primary_key=True, server_default=text("gen_random_uuid()")),
    Column(
        "pet_id",
        Uuid,
        ForeignKey("pets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("checkup_date", Date, nullable=False),
    Column("vet_name", String(120)),
    Column("weight_kg", Numeric(5, 2)),
    Column("vet_notes", Text),
    Column("next_checkup_date", Date),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
    CheckConstraint("weight_kg > 0", name="weight_kg_positive"),
    CheckConstraint(
        "next_checkup_date IS NULL OR next_checkup_date >= checkup_date",
        name="next_checkup_after_checkup",
    ),
)

adoption_applications = Table(
    "adoption_applications",
    metadata,
    Column("id", Uuid, primary_key=True, server_default=text("gen_random_uuid()")),
    Column(
        "pet_id",
        Uuid,
        ForeignKey("pets.id", ondelete="RESTRICT"),
        nullable=False,
    ),
    Column(
        "applicant_id",
        Uuid,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    ),
    Column(
        "status",
        enum_column_type(ApplicationStatus, "application_status"),
        nullable=False,
        server_default=ApplicationStatus.PENDING.value,
    ),
    Column(
        "housing_type",
        enum_column_type(HousingType, "housing_type"),
        nullable=False,
    ),
    Column("has_garden", Boolean),
    Column("other_pets", Text),
    Column("experience", Text),
    Column("message", Text),
    Column("city", String(80)),
    Column("contact_phone", String(30)),
    Column("shelter_notes", Text),
    Column("decided_at", DateTime(timezone=True)),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
    CheckConstraint(
        "(status = 'pending') = (decided_at IS NULL)",
        name="decided_at_matches_status",
    ),
    Index(
        "uq_adoption_applications_one_pending_per_applicant",
        "pet_id",
        "applicant_id",
        unique=True,
        postgresql_where=text("status = 'pending'"),
    ),
    Index(
        "uq_adoption_applications_one_approved_per_pet",
        "pet_id",
        unique=True,
        postgresql_where=text("status = 'approved'"),
    ),
    Index("ix_adoption_applications_pet_id_status", "pet_id", "status"),
)

favourites = Table(
    "favourites",
    metadata,
    Column(
        "user_id",
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "pet_id",
        Uuid,
        ForeignKey("pets.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    ),
    Column(
        "created_at",
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    ),
)
