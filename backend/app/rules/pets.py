from app.domain.enums.pets import PetStatus

EDITABLE_STATUSES = frozenset({PetStatus.AVAILABLE, PetStatus.RESERVED})


def can_edit(status: PetStatus) -> bool:
    return status in EDITABLE_STATUSES


def can_archive(status: PetStatus) -> bool:
    return status == PetStatus.AVAILABLE
