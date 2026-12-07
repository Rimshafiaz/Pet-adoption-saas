from collections.abc import Callable, Mapping
from typing import Any
from uuid import UUID

from app.application.exceptions import HealthRecordNotFoundError, PetNotFoundError
from app.application.ports import HealthRecordRepository, PetRepository, UnitOfWork
from app.application.schemas.health import (
    CheckupCreate,
    CheckupUpdate,
    VaccinationCreate,
    VaccinationUpdate,
)
from app.domain.entities.health import HealthCheckup, Vaccination


class HealthRecordService:
    def __init__(
        self, pets: PetRepository, records: HealthRecordRepository, uow: UnitOfWork
    ) -> None:
        self.pets = pets
        self.records = records
        self.uow = uow

    def add_vaccination(
        self, shelter_id: UUID, pet_id: UUID, data: VaccinationCreate
    ) -> Vaccination:
        return self._add(
            shelter_id, pet_id, Vaccination(pet_id=pet_id, **data.model_dump())
        )

    def update_vaccination(
        self,
        shelter_id: UUID,
        pet_id: UUID,
        vaccination_id: UUID,
        data: VaccinationUpdate,
    ) -> Vaccination:
        return self._update(
            shelter_id,
            pet_id,
            self.records.get_vaccination,
            vaccination_id,
            data.model_dump(exclude_unset=True),
        )

    def delete_vaccination(
        self, shelter_id: UUID, pet_id: UUID, vaccination_id: UUID
    ) -> None:
        self._delete(shelter_id, pet_id, self.records.get_vaccination, vaccination_id)

    def add_checkup(
        self, shelter_id: UUID, pet_id: UUID, data: CheckupCreate
    ) -> HealthCheckup:
        return self._add(
            shelter_id, pet_id, HealthCheckup(pet_id=pet_id, **data.model_dump())
        )

    def update_checkup(
        self,
        shelter_id: UUID,
        pet_id: UUID,
        checkup_id: UUID,
        data: CheckupUpdate,
    ) -> HealthCheckup:
        return self._update(
            shelter_id,
            pet_id,
            self.records.get_checkup,
            checkup_id,
            data.model_dump(exclude_unset=True),
        )

    def delete_checkup(self, shelter_id: UUID, pet_id: UUID, checkup_id: UUID) -> None:
        self._delete(shelter_id, pet_id, self.records.get_checkup, checkup_id)

    def _add[Record: (Vaccination, HealthCheckup)](
        self, shelter_id: UUID, pet_id: UUID, record: Record
    ) -> Record:
        try:
            self._lock_editable_pet(shelter_id, pet_id)
            self.records.add(record)
            self.uow.commit()
        except Exception:
            self.uow.rollback()
            raise
        return record

    def _update[Record: (Vaccination, HealthCheckup)](
        self,
        shelter_id: UUID,
        pet_id: UUID,
        get_record: Callable[[UUID, UUID], Record | None],
        record_id: UUID,
        changes: Mapping[str, Any],
    ) -> Record:
        try:
            record = self._locked_record(shelter_id, pet_id, get_record, record_id)
            record.change(changes)
            self.uow.commit()
        except Exception:
            self.uow.rollback()
            raise
        return record

    def _delete[Record: (Vaccination, HealthCheckup)](
        self,
        shelter_id: UUID,
        pet_id: UUID,
        get_record: Callable[[UUID, UUID], Record | None],
        record_id: UUID,
    ) -> None:
        try:
            record = self._locked_record(shelter_id, pet_id, get_record, record_id)
            self.records.delete(record)
            self.uow.commit()
        except Exception:
            self.uow.rollback()
            raise

    def _lock_editable_pet(self, shelter_id: UUID, pet_id: UUID) -> None:
        pet = self.pets.get_for_shelter(shelter_id, pet_id, lock=True)
        if pet is None:
            raise PetNotFoundError
        pet.ensure_health_records_editable()

    def _locked_record[Record: (Vaccination, HealthCheckup)](
        self,
        shelter_id: UUID,
        pet_id: UUID,
        get_record: Callable[[UUID, UUID], Record | None],
        record_id: UUID,
    ) -> Record:
        self._lock_editable_pet(shelter_id, pet_id)
        record = get_record(pet_id, record_id)
        if record is None:
            raise HealthRecordNotFoundError
        return record
