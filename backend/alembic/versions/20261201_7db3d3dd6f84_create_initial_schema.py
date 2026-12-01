"""create initial schema

Revision ID: 7db3d3dd6f84
Revises:
Create Date: 2026-12-01 22:30:15.343685

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "7db3d3dd6f84"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APPLICATION_TABLES = (
    "users",
    "shelters",
    "pets",
    "pet_photos",
    "vaccinations",
    "health_checkups",
    "adoption_applications",
    "favourites",
)


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column(
            "role",
            sa.Enum(
                "adopter",
                "shelter",
                name="user_role",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["id"],
            ["auth.users.id"],
            name=op.f("fk_users_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
    )
    op.create_table(
        "shelters",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("city", sa.String(length=80), nullable=False),
        sa.Column("phone", sa.String(length=30), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_shelters_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_shelters")),
    )
    op.create_table(
        "pets",
        sa.Column(
            "id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column("shelter_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column(
            "species",
            sa.Enum(
                "dog",
                "cat",
                "rabbit",
                "bird",
                "other",
                name="species",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("breed", sa.String(length=80), nullable=True),
        sa.Column(
            "sex",
            sa.Enum(
                "male",
                "female",
                "unknown",
                name="sex",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("age_months", sa.Integer(), nullable=True),
        sa.Column(
            "size",
            sa.Enum(
                "small",
                "medium",
                "large",
                "unknown",
                name="size",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("temperament", sa.Text(), nullable=True),
        sa.Column(
            "spay_neuter_status",
            sa.Enum(
                "yes",
                "no",
                "unknown",
                name="spay_neuter_status",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            server_default="unknown",
            nullable=False,
        ),
        sa.Column("medical_conditions", sa.Text(), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "available",
                "reserved",
                "adopted",
                "archived",
                name="pet_status",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            server_default="available",
            nullable=False,
        ),
        sa.Column("adopter_id", sa.Uuid(), nullable=True),
        sa.Column("adopted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status <> 'adopted' OR adopted_at IS NOT NULL",
            name=op.f("ck_pets_adopted_requires_adopted_at"),
        ),
        sa.CheckConstraint(
            "status = 'adopted' OR (adopter_id IS NULL AND adopted_at IS NULL)",
            name=op.f("ck_pets_adoption_fields_only_when_adopted"),
        ),
        sa.CheckConstraint(
            "age_months >= 0", name=op.f("ck_pets_age_months_non_negative")
        ),
        sa.ForeignKeyConstraint(
            ["adopter_id"],
            ["users.id"],
            name=op.f("fk_pets_adopter_id_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["shelter_id"],
            ["shelters.user_id"],
            name=op.f("fk_pets_shelter_id_shelters"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_pets")),
    )
    op.create_index(op.f("ix_pets_adopter_id"), "pets", ["adopter_id"], unique=False)
    op.create_index(op.f("ix_pets_shelter_id"), "pets", ["shelter_id"], unique=False)
    op.create_index(
        "ix_pets_status_species", "pets", ["status", "species"], unique=False
    )
    op.create_table(
        "adoption_applications",
        sa.Column(
            "id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column("pet_id", sa.Uuid(), nullable=False),
        sa.Column("applicant_id", sa.Uuid(), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "pending",
                "approved",
                "rejected",
                "withdrawn",
                name="application_status",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            server_default="pending",
            nullable=False,
        ),
        sa.Column(
            "housing_type",
            sa.Enum(
                "house",
                "apartment",
                "other",
                name="housing_type",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("has_garden", sa.Boolean(), nullable=True),
        sa.Column("other_pets", sa.Text(), nullable=True),
        sa.Column("experience", sa.Text(), nullable=True),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("shelter_notes", sa.Text(), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "(status = 'pending') = (decided_at IS NULL)",
            name=op.f("ck_adoption_applications_decided_at_matches_status"),
        ),
        sa.ForeignKeyConstraint(
            ["applicant_id"],
            ["users.id"],
            name=op.f("fk_adoption_applications_applicant_id_users"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["pet_id"],
            ["pets.id"],
            name=op.f("fk_adoption_applications_pet_id_pets"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_adoption_applications")),
    )
    op.create_index(
        op.f("ix_adoption_applications_applicant_id"),
        "adoption_applications",
        ["applicant_id"],
        unique=False,
    )
    op.create_index(
        "ix_adoption_applications_pet_id_status",
        "adoption_applications",
        ["pet_id", "status"],
        unique=False,
    )
    op.create_index(
        "uq_adoption_applications_one_approved_per_pet",
        "adoption_applications",
        ["pet_id"],
        unique=True,
        postgresql_where=sa.text("status = 'approved'"),
    )
    op.create_index(
        "uq_adoption_applications_one_pending_per_applicant",
        "adoption_applications",
        ["pet_id", "applicant_id"],
        unique=True,
        postgresql_where=sa.text("status = 'pending'"),
    )
    op.create_table(
        "favourites",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("pet_id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["pet_id"],
            ["pets.id"],
            name=op.f("fk_favourites_pet_id_pets"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_favourites_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", "pet_id", name=op.f("pk_favourites")),
    )
    op.create_index(
        op.f("ix_favourites_pet_id"), "favourites", ["pet_id"], unique=False
    )
    op.create_table(
        "health_checkups",
        sa.Column(
            "id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column("pet_id", sa.Uuid(), nullable=False),
        sa.Column("checkup_date", sa.Date(), nullable=False),
        sa.Column("vet_name", sa.String(length=120), nullable=True),
        sa.Column("weight_kg", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("vet_notes", sa.Text(), nullable=True),
        sa.Column("next_checkup_date", sa.Date(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "next_checkup_date IS NULL OR next_checkup_date >= checkup_date",
            name=op.f("ck_health_checkups_next_checkup_after_checkup"),
        ),
        sa.CheckConstraint(
            "weight_kg > 0", name=op.f("ck_health_checkups_weight_kg_positive")
        ),
        sa.ForeignKeyConstraint(
            ["pet_id"],
            ["pets.id"],
            name=op.f("fk_health_checkups_pet_id_pets"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_health_checkups")),
    )
    op.create_index(
        op.f("ix_health_checkups_pet_id"), "health_checkups", ["pet_id"], unique=False
    )
    op.create_table(
        "pet_photos",
        sa.Column(
            "id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column("pet_id", sa.Uuid(), nullable=False),
        sa.Column("url", sa.String(length=500), nullable=False),
        sa.Column("cloudinary_public_id", sa.String(length=255), nullable=False),
        sa.Column(
            "is_primary", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["pet_id"],
            ["pets.id"],
            name=op.f("fk_pet_photos_pet_id_pets"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_pet_photos")),
    )
    op.create_index(
        op.f("ix_pet_photos_pet_id"), "pet_photos", ["pet_id"], unique=False
    )
    op.create_index(
        "uq_pet_photos_one_primary_per_pet",
        "pet_photos",
        ["pet_id"],
        unique=True,
        postgresql_where=sa.text("is_primary"),
    )
    op.create_table(
        "vaccinations",
        sa.Column(
            "id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column("pet_id", sa.Uuid(), nullable=False),
        sa.Column("vaccine_name", sa.String(length=120), nullable=False),
        sa.Column("administered_on", sa.Date(), nullable=False),
        sa.Column("next_due_on", sa.Date(), nullable=True),
        sa.Column("administered_by", sa.String(length=120), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "next_due_on IS NULL OR next_due_on >= administered_on",
            name=op.f("ck_vaccinations_next_due_after_administered"),
        ),
        sa.ForeignKeyConstraint(
            ["pet_id"],
            ["pets.id"],
            name=op.f("fk_vaccinations_pet_id_pets"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_vaccinations")),
    )
    op.create_index(
        op.f("ix_vaccinations_pet_id"), "vaccinations", ["pet_id"], unique=False
    )
    for table in APPLICATION_TABLES:
        op.execute(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f("ix_vaccinations_pet_id"), table_name="vaccinations")
    op.drop_table("vaccinations")
    op.drop_index(
        "uq_pet_photos_one_primary_per_pet",
        table_name="pet_photos",
        postgresql_where=sa.text("is_primary"),
    )
    op.drop_index(op.f("ix_pet_photos_pet_id"), table_name="pet_photos")
    op.drop_table("pet_photos")
    op.drop_index(op.f("ix_health_checkups_pet_id"), table_name="health_checkups")
    op.drop_table("health_checkups")
    op.drop_index(op.f("ix_favourites_pet_id"), table_name="favourites")
    op.drop_table("favourites")
    op.drop_index(
        "uq_adoption_applications_one_pending_per_applicant",
        table_name="adoption_applications",
        postgresql_where=sa.text("status = 'pending'"),
    )
    op.drop_index(
        "uq_adoption_applications_one_approved_per_pet",
        table_name="adoption_applications",
        postgresql_where=sa.text("status = 'approved'"),
    )
    op.drop_index(
        "ix_adoption_applications_pet_id_status", table_name="adoption_applications"
    )
    op.drop_index(
        op.f("ix_adoption_applications_applicant_id"),
        table_name="adoption_applications",
    )
    op.drop_table("adoption_applications")
    op.drop_index("ix_pets_status_species", table_name="pets")
    op.drop_index(op.f("ix_pets_shelter_id"), table_name="pets")
    op.drop_index(op.f("ix_pets_adopter_id"), table_name="pets")
    op.drop_table("pets")
    op.drop_table("shelters")
    op.drop_table("users")
