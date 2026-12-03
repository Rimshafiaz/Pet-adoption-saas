from enum import StrEnum


class ApplicationStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


class HousingType(StrEnum):
    HOUSE = "house"
    APARTMENT = "apartment"
    OTHER = "other"
