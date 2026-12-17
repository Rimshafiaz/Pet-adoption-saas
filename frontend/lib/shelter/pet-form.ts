import type { PetCreate, PetRead, PetSex, PetSize, PetUpdate, SpayNeuterStatus, Species } from "@/lib/api/types";
import { emptyFormErrors, type FormErrors } from "@/lib/api/validation";
import { LISTED_SPECIES, SEXES, SIZES } from "@/lib/pets/filters";

export const PET_LIMITS = {
  name: 80,
  breed: 80,
  description: 5000,
  temperament: 2000,
  medicalConditions: 5000,
} as const;
export const MAX_AGE_MONTHS = 600;
export const SPAY_NEUTER: readonly SpayNeuterStatus[] = ["yes", "no", "unknown"];
export const BIRD_TYPES = ["Budgie", "Cockatiel", "Lovebird", "Finch"] as const;
export const SPECIES_RULE = "Shelters can only list dogs, cats, rabbits and birds";
export const BIRD_RULE = "Birds must be a budgie, cockatiel, lovebird or finch";

export function birdType(breed: string): string | null {
  const typed = breed.trim().toLowerCase();
  return BIRD_TYPES.find((bird) => bird.toLowerCase() === typed) ?? null;
}

export type PetFormValues = {
  name: string;
  species: string;
  breed: string;
  sex: string;
  ageYears: string;
  ageMonths: string;
  size: string;
  spayNeuter: string;
  description: string;
  temperament: string;
  medicalConditions: string;
};

export const EMPTY_PET_FORM: PetFormValues = {
  name: "",
  species: "",
  breed: "",
  sex: "unknown",
  ageYears: "",
  ageMonths: "",
  size: "unknown",
  spayNeuter: "unknown",
  description: "",
  temperament: "",
  medicalConditions: "",
};

export function petFormFrom(data: FormData): PetFormValues {
  const text = (name: string) => {
    const value = data.get(name);
    return typeof value === "string" ? value : "";
  };
  return {
    name: text("name"),
    species: text("species"),
    breed: text("breed"),
    sex: text("sex"),
    ageYears: text("age_years"),
    ageMonths: text("age_months"),
    size: text("size"),
    spayNeuter: text("spay_neuter_status"),
    description: text("description"),
    temperament: text("temperament"),
    medicalConditions: text("medical_conditions"),
  };
}

export function formValuesFromPet(pet: PetRead): PetFormValues {
  const age = pet.age_months;
  return {
    name: pet.name,
    species: pet.species,
    breed: pet.breed ?? "",
    sex: pet.sex,
    ageYears: age === null ? "" : String(Math.floor(age / 12)),
    ageMonths: age === null ? "" : String(age % 12),
    size: pet.size,
    spayNeuter: pet.spay_neuter_status,
    description: pet.description ?? "",
    temperament: pet.temperament ?? "",
    medicalConditions: pet.medical_conditions ?? "",
  };
}

const WHOLE = /^\d{1,3}$/;

type Age = { ok: true; months: number | null } | { ok: false; message: string };

export function ageFrom(years: string, months: string): Age {
  const y = years.trim();
  const m = months.trim();
  if (y === "" && m === "") return { ok: true, months: null };
  if ((y !== "" && !WHOLE.test(y)) || (m !== "" && !WHOLE.test(m))) {
    return { ok: false, message: "Use whole numbers for years and months" };
  }
  const yearCount = y === "" ? 0 : Number(y);
  const monthCount = m === "" ? 0 : Number(m);
  if (monthCount > 11) return { ok: false, message: "Months must be between 0 and 11" };
  const total = yearCount * 12 + monthCount;
  if (total > MAX_AGE_MONTHS) return { ok: false, message: "Age can’t be more than 50 years" };
  return { ok: true, months: total };
}

const optional = (value: string) => value.trim() || null;

function oneOf<T extends string>(allowed: readonly T[], value: string): value is T {
  return (allowed as readonly string[]).includes(value);
}

export function validatePetForm(values: PetFormValues, original: PetFormValues = EMPTY_PET_FORM): FormErrors {
  const errors = emptyFormErrors();
  const tooLong = (key: string, value: string, max: number) => {
    if (value.trim().length > max) errors.fields[key] = `Use ${max} characters or fewer`;
  };
  if (values.name.trim() === "") errors.fields.name = "Enter the pet’s name";
  tooLong("name", values.name, PET_LIMITS.name);
  const speciesChanged = values.species !== original.species;
  if (values.species === "") errors.fields.species = "Choose a species";
  else if (speciesChanged && !oneOf(LISTED_SPECIES, values.species)) errors.fields.species = SPECIES_RULE;
  const breedChanged = speciesChanged || values.breed.trim() !== original.breed.trim();
  if (values.species === "bird" && breedChanged && birdType(values.breed) === null) errors.fields.breed = BIRD_RULE;
  if (!oneOf(SEXES, values.sex)) errors.fields.sex = "Choose an option";
  if (!oneOf(SIZES, values.size)) errors.fields.size = "Choose a size";
  if (!oneOf(SPAY_NEUTER, values.spayNeuter)) errors.fields.spay_neuter_status = "Choose an option";
  tooLong("breed", values.breed, PET_LIMITS.breed);
  tooLong("description", values.description, PET_LIMITS.description);
  tooLong("temperament", values.temperament, PET_LIMITS.temperament);
  tooLong("medical_conditions", values.medicalConditions, PET_LIMITS.medicalConditions);
  const age = ageFrom(values.ageYears, values.ageMonths);
  if (!age.ok) errors.fields.age_months = age.message;
  return errors;
}

export function buildPetCreate(values: PetFormValues): PetCreate {
  const age = ageFrom(values.ageYears, values.ageMonths);
  return {
    name: values.name.trim(),
    species: values.species as Species,
    breed: optional(values.breed),
    sex: values.sex as PetSex,
    age_months: age.ok ? age.months : null,
    size: values.size as PetSize,
    spay_neuter_status: values.spayNeuter as SpayNeuterStatus,
    description: optional(values.description),
    temperament: optional(values.temperament),
    medical_conditions: optional(values.medicalConditions),
  };
}

export function buildPetUpdate(values: PetFormValues, pet: PetRead): PetUpdate {
  const next = buildPetCreate(values);
  const changes: PetUpdate = {};
  const keys = Object.keys(next) as (keyof PetCreate)[];
  for (const key of keys) {
    const before = key === "spay_neuter_status" ? pet.spay_neuter_status : pet[key];
    if (next[key] !== before) Object.assign(changes, { [key]: next[key] });
  }
  return changes;
}
