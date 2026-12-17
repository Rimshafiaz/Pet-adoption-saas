import uuid

import pytest
from sqlalchemy import text

from app.domain.entities.pet import Pet
from app.domain.enums.pets import BirdType, PetSex, PetSize, Species
from app.domain.exceptions import UnlistableAnimalError

NEW_PET = {"name": "Bella", "species": "dog", "sex": "female", "size": "medium"}


def make_pet(**overrides) -> Pet:
    fields = {
        "shelter_id": uuid.uuid4(),
        "name": "Mitthu",
        "species": Species.BIRD,
        "breed": "Budgie",
        "sex": PetSex.UNKNOWN,
        "size": PetSize.SMALL,
    }
    return Pet(**(fields | overrides))


def field_of(error: pytest.ExceptionInfo[UnlistableAnimalError]) -> str:
    return error.value.field


@pytest.mark.parametrize("species", [Species.DOG, Species.CAT, Species.RABBIT])
@pytest.mark.parametrize("breed", [None, "Persian", "Lionhead mix"])
def test_dogs_cats_and_rabbits_keep_any_breed(species, breed):
    assert make_pet(species=species, breed=breed).breed == breed


@pytest.mark.parametrize("bird", list(BirdType))
def test_every_approved_bird_is_listable(bird):
    stored = make_pet(breed=bird.value).breed
    assert stored == bird.value
    assert type(stored) is str


@pytest.mark.parametrize(
    ("typed", "stored"),
    [("budgie", "Budgie"), ("  COCKATIEL ", "Cockatiel"), ("loveBird", "Lovebird")],
)
def test_bird_names_are_normalised(typed, stored):
    assert make_pet(breed=typed).breed == stored


def test_other_species_cannot_be_listed():
    with pytest.raises(UnlistableAnimalError) as error:
        make_pet(species=Species.OTHER, breed="Tiger")
    assert field_of(error) == "species"


@pytest.mark.parametrize(
    "breed", [None, "", "Ringneck parrot", "Alexandrine", "Tiger", "Pigeon"]
)
def test_birds_outside_the_approved_list_are_rejected(breed):
    with pytest.raises(UnlistableAnimalError) as error:
        make_pet(breed=breed)
    assert field_of(error) == "breed"


def legacy_pet(species: Species, breed: str | None) -> Pet:
    pet = make_pet()
    pet.species, pet.breed = species, breed
    return pet


@pytest.mark.parametrize(
    ("species", "breed"), [(Species.OTHER, None), (Species.BIRD, "Ringneck parrot")]
)
def test_legacy_pets_stay_editable_when_species_and_breed_are_untouched(species, breed):
    pet = legacy_pet(species, breed)
    pet.update_details({"name": "Pista", "description": "Talks a little"})
    assert (pet.name, pet.species, pet.breed) == ("Pista", species, breed)


def test_legacy_bird_can_be_corrected_to_an_approved_bird():
    pet = legacy_pet(Species.BIRD, "Ringneck parrot")
    pet.update_details({"breed": "lovebird"})
    assert pet.breed == "Lovebird"


@pytest.mark.parametrize(
    ("start", "changes", "field"),
    [
        (Species.DOG, {"species": Species.OTHER}, "species"),
        (Species.DOG, {"species": Species.BIRD, "breed": "Python"}, "breed"),
        (Species.DOG, {"species": Species.BIRD}, "breed"),
        (Species.BIRD, {"breed": "Macaw"}, "breed"),
    ],
)
def test_edits_cannot_turn_a_pet_into_an_unlisted_animal(start, changes, field):
    pet = make_pet(species=start, breed="Beagle" if start == Species.DOG else "Finch")
    before = (pet.species, pet.breed)
    with pytest.raises(UnlistableAnimalError) as error:
        pet.update_details(changes)
    assert field_of(error) == field
    assert (pet.species, pet.breed) == before


def test_changing_a_bird_to_a_dog_keeps_free_text_breed():
    pet = make_pet()
    pet.update_details({"species": Species.DOG, "breed": "Labrador"})
    assert (pet.species, pet.breed) == (Species.DOG, "Labrador")


@pytest.fixture
def shelter(make_shelter) -> uuid.UUID:
    return make_shelter("Shelter A")


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"species": "other", "breed": "Tiger"}, "species"),
        ({"species": "bird", "breed": "Ringneck parrot"}, "breed"),
        ({"species": "bird"}, "breed"),
    ],
)
def test_api_rejects_unlisted_animals_with_a_field_error(api, db, shelter, body, field):
    api.login(shelter)
    before = db.execute(text("SELECT count(*) FROM pets")).scalar_one()
    response = api.post("/pets", json={**NEW_PET, **body})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", field]
    assert db.execute(text("SELECT count(*) FROM pets")).scalar_one() == before


def test_api_stores_the_normalised_bird_name(api, shelter):
    api.login(shelter)
    response = api.post(
        "/pets", json={**NEW_PET, "species": "bird", "breed": " cockatiel "}
    )
    assert response.status_code == 201, response.text
    assert response.json()["breed"] == "Cockatiel"


def insert_legacy_pet(db, shelter_id: uuid.UUID, species: str, breed: str | None):
    pet_id = uuid.uuid4()
    db.execute(
        text(
            "INSERT INTO pets (id, shelter_id, name, species, breed, sex, size, "
            "spay_neuter_status, status) VALUES (:id, :shelter, 'Pista', "
            ":species, :breed, 'unknown', 'small', 'unknown', 'available')"
        ),
        {"id": pet_id, "shelter": shelter_id, "species": species, "breed": breed},
    )
    db.commit()
    return pet_id


@pytest.mark.parametrize(
    ("species", "breed"), [("other", None), ("bird", "Ringneck parrot")]
)
def test_legacy_pets_stay_visible_and_editable(api, db, shelter, species, breed):
    pet_id = insert_legacy_pet(db, shelter, species, breed)
    api.login(None)
    public = api.get(f"/pets/{pet_id}")
    assert public.status_code == 200
    assert (public.json()["species"], public.json()["breed"]) == (species, breed)
    api.login(shelter)
    edit = api.patch(f"/pets/{pet_id}", json={"description": "Still here"})
    assert edit.status_code == 200, edit.text
    assert (edit.json()["species"], edit.json()["breed"]) == (species, breed)
    blocked = api.patch(f"/pets/{pet_id}", json={"species": "other", "breed": "Tiger"})
    assert blocked.status_code == 422
