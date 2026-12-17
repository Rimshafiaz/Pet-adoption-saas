import assert from "node:assert/strict";
import { test } from "node:test";

import {
  ageFrom,
  BIRD_RULE,
  BIRD_TYPES,
  birdType,
  buildPetCreate,
  buildPetUpdate,
  EMPTY_PET_FORM,
  formValuesFromPet,
  petFormFrom,
  SPECIES_RULE,
  validatePetForm,
  type PetFormValues,
} from "@/lib/shelter/pet-form";

import { pet } from "../support/pets";

const valid: PetFormValues = { ...EMPTY_PET_FORM, name: "Biscuit", species: "dog" };

test("age: both empty means unknown, years and months combine into total months", () => {
  assert.deepEqual(ageFrom("", ""), { ok: true, months: null });
  assert.deepEqual(ageFrom(" ", "  "), { ok: true, months: null });
  assert.deepEqual(ageFrom("2", "3"), { ok: true, months: 27 });
  assert.deepEqual(ageFrom("", "5"), { ok: true, months: 5 });
  assert.deepEqual(ageFrom("1", ""), { ok: true, months: 12 });
  assert.deepEqual(ageFrom("0", "0"), { ok: true, months: 0 });
  assert.deepEqual(ageFrom("50", "0"), { ok: true, months: 600 });
});

test("age: rejects fractions, negatives, text, months over 11 and more than 50 years", () => {
  for (const [y, m] of [
    ["1.5", ""],
    ["-1", ""],
    ["two", ""],
    ["", "1e2"],
    ["1000", ""],
  ]) {
    assert.equal(ageFrom(y, m).ok, false, `${y}/${m}`);
  }
  assert.deepEqual(ageFrom("1", "12"), { ok: false, message: "Months must be between 0 and 11" });
  assert.deepEqual(ageFrom("50", "1"), { ok: false, message: "Age can’t be more than 50 years" });
});

test("validation: name and species are required; enums must be known values", () => {
  const errors = validatePetForm({ ...EMPTY_PET_FORM, name: "   ", sex: "x", size: "huge", spayNeuter: "maybe" });
  assert.deepEqual(Object.keys(errors.fields).sort(), ["name", "sex", "size", "spay_neuter_status", "species"]);
  assert.deepEqual(validatePetForm(valid).fields, {});
});

test("validation: limits match the backend, measured after trimming", () => {
  assert.equal(validatePetForm({ ...valid, name: "a".repeat(80) }).fields.name, undefined);
  assert.match(validatePetForm({ ...valid, name: "a".repeat(81) }).fields.name ?? "", /80 characters/);
  assert.equal(validatePetForm({ ...valid, name: ` ${"a".repeat(80)} ` }).fields.name, undefined);
  assert.ok(validatePetForm({ ...valid, breed: "b".repeat(81) }).fields.breed);
  assert.ok(validatePetForm({ ...valid, description: "d".repeat(5001) }).fields.description);
  assert.equal(validatePetForm({ ...valid, description: "d".repeat(5000) }).fields.description, undefined);
  assert.ok(validatePetForm({ ...valid, temperament: "t".repeat(2001) }).fields.temperament);
  assert.ok(validatePetForm({ ...valid, medicalConditions: "m".repeat(5001) }).fields.medical_conditions);
  assert.ok(validatePetForm({ ...valid, ageMonths: "13" }).fields.age_months);
});

test("create payload trims text and sends empty optional fields as null", () => {
  assert.deepEqual(
    buildPetCreate({ ...valid, name: "  Biscuit ", breed: "  ", ageYears: "2", ageMonths: "1", description: " Hi " }),
    {
      name: "Biscuit",
      species: "dog",
      breed: null,
      sex: "unknown",
      age_months: 25,
      size: "unknown",
      spay_neuter_status: "unknown",
      description: "Hi",
      temperament: null,
      medical_conditions: null,
    },
  );
});

test("create payload never includes workflow or ownership fields", () => {
  const keys = Object.keys(buildPetCreate(valid));
  for (const forbidden of ["status", "shelter_id", "adopter_id", "adopted_at", "id"]) {
    assert.equal(keys.includes(forbidden), false, forbidden);
  }
});

test("form values round-trip from a pet, splitting the age", () => {
  const values = formValuesFromPet(pet({ age_months: 27, breed: null, description: "Calm" }));
  assert.equal(values.ageYears, "2");
  assert.equal(values.ageMonths, "3");
  assert.equal(values.breed, "");
  assert.equal(values.description, "Calm");
  const unknown = formValuesFromPet(pet({ age_months: null }));
  assert.equal(unknown.ageYears, "");
  assert.equal(unknown.ageMonths, "");
});

test("update payload contains only changed fields, including clearing a value to null", () => {
  const original = pet({ breed: "Beagle mix", age_months: 26, description: "Calm" });
  const values = formValuesFromPet(original);
  assert.deepEqual(buildPetUpdate(values, original), {});
  assert.deepEqual(buildPetUpdate({ ...values, name: "Biscuit Jr", breed: "" }, original), {
    name: "Biscuit Jr",
    breed: null,
  });
  assert.deepEqual(buildPetUpdate({ ...values, ageYears: "", ageMonths: "" }, original), { age_months: null });
  assert.deepEqual(buildPetUpdate({ ...values, spayNeuter: "no" }, original), { spay_neuter_status: "no" });
  assert.deepEqual(buildPetUpdate({ ...values, description: " Calm " }, original), {});
});

test("form data is read by field name, with missing fields as empty strings", () => {
  const data = new FormData();
  data.set("name", "Miso");
  data.set("age_years", "1");
  data.set("spay_neuter_status", "yes");
  const values = petFormFrom(data);
  assert.equal(values.name, "Miso");
  assert.equal(values.ageYears, "1");
  assert.equal(values.spayNeuter, "yes");
  assert.equal(values.species, "");
});

test("listable animals: only dogs, cats, rabbits and birds can be chosen for a new pet", () => {
  for (const species of ["dog", "cat", "rabbit"]) {
    assert.deepEqual(validatePetForm({ ...valid, species }).fields, {}, species);
  }
  assert.equal(validatePetForm({ ...valid, species: "other" }).fields.species, SPECIES_RULE);
  assert.equal(validatePetForm({ ...valid, species: "" }).fields.species, "Choose a species");
});

test("listable animals: birds must be a budgie, cockatiel, lovebird or finch", () => {
  for (const breed of BIRD_TYPES) {
    assert.deepEqual(validatePetForm({ ...valid, species: "bird", breed }).fields, {}, breed);
  }
  assert.deepEqual(validatePetForm({ ...valid, species: "bird", breed: " budgie " }).fields, {});
  for (const breed of ["", "Ringneck parrot", "Tiger"]) {
    assert.equal(validatePetForm({ ...valid, species: "bird", breed }).fields.breed, BIRD_RULE, breed);
  }
  assert.equal(birdType(" LOVEBIRD "), "Lovebird");
  assert.equal(birdType("parrot"), null);
});

test("listable animals: legacy pets can still be edited if species and breed are left alone", () => {
  const other = formValuesFromPet(pet({ species: "other", breed: null }));
  assert.deepEqual(validatePetForm({ ...other, description: "Still here" }, other).fields, {});
  const ringneck = formValuesFromPet(pet({ species: "bird", breed: "Ringneck parrot" }));
  assert.deepEqual(validatePetForm({ ...ringneck, name: "Pista" }, ringneck).fields, {});
  assert.equal(validatePetForm({ ...ringneck, breed: "Macaw" }, ringneck).fields.breed, BIRD_RULE);
  assert.deepEqual(validatePetForm({ ...ringneck, breed: "Finch" }, ringneck).fields, {});
  const dog = formValuesFromPet(pet());
  assert.equal(validatePetForm({ ...dog, species: "other" }, dog).fields.species, SPECIES_RULE);
  assert.equal(validatePetForm({ ...dog, species: "bird" }, dog).fields.breed, BIRD_RULE);
});
