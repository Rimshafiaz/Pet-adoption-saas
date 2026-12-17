from enum import StrEnum


class Species(StrEnum):
    DOG = "dog"
    CAT = "cat"
    RABBIT = "rabbit"
    BIRD = "bird"
    OTHER = "other"


class BirdType(StrEnum):
    BUDGIE = "Budgie"
    COCKATIEL = "Cockatiel"
    LOVEBIRD = "Lovebird"
    FINCH = "Finch"


class PetSex(StrEnum):
    MALE = "male"
    FEMALE = "female"
    UNKNOWN = "unknown"


class PetSize(StrEnum):
    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"
    UNKNOWN = "unknown"


class SpayNeuterStatus(StrEnum):
    YES = "yes"
    NO = "no"
    UNKNOWN = "unknown"


class PetStatus(StrEnum):
    AVAILABLE = "available"
    RESERVED = "reserved"
    ADOPTED = "adopted"
    ARCHIVED = "archived"
