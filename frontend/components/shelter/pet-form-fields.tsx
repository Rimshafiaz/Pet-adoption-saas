"use client";

import { useState } from "react";

import { Field, Input, Select, Textarea } from "@/components/ui/field";
import type { FormErrors } from "@/lib/api/validation";
import { LISTED_SPECIES, SEXES, SIZES } from "@/lib/pets/filters";
import { sexLabel, sizeLabel, speciesLabel } from "@/lib/pets/format";
import type { Species } from "@/lib/api/types";
import { BIRD_TYPES, birdType, PET_LIMITS, SPAY_NEUTER, type PetFormValues } from "@/lib/shelter/pet-form";

const SPAY_LABELS = { yes: "Yes", no: "No", unknown: "Unknown" } as const;

export function PetFormFields({
  values,
  errors,
  disabled,
}: {
  values: PetFormValues;
  errors: FormErrors;
  disabled: boolean;
}) {
  const e = errors.fields;
  const ageHint = "Leave both empty if the age isn’t known.";
  const [species, setSpecies] = useState(values.species);
  const speciesOptions: Species[] = [...LISTED_SPECIES];
  if (values.species !== "" && !speciesOptions.includes(values.species as Species)) {
    speciesOptions.push(values.species as Species);
  }
  const startedAsBird = values.species === "bird";
  const legacyBird = startedAsBird && values.breed.trim() !== "" && birdType(values.breed) === null;
  const birdDefault = startedAsBird ? (birdType(values.breed) ?? values.breed) : "";
  return (
    <div className="grid gap-5">
      <div className="grid gap-5 sm:grid-cols-2">
        <Field label="Name" error={e.name} className="sm:col-span-2">
          {(control) => (
            <Input
              {...control}
              name="name"
              defaultValue={values.name}
              maxLength={PET_LIMITS.name}
              autoComplete="off"
              required
              disabled={disabled}
            />
          )}
        </Field>
        <Field label="Species" error={e.species}>
          {(control) => (
            <Select
              {...control}
              name="species"
              defaultValue={values.species}
              onChange={(event) => setSpecies(event.target.value)}
              required
              disabled={disabled}
            >
              <option value="" disabled>
                Choose…
              </option>
              {speciesOptions.map((option) => (
                <option key={option} value={option}>
                  {LISTED_SPECIES.includes(option) ? speciesLabel(option) : `${speciesLabel(option)} (no longer listed)`}
                </option>
              ))}
            </Select>
          )}
        </Field>
        {species === "bird" ? (
          <Field key="bird-type" label="Type of bird" error={e.breed}>
            {(control) => (
              <Select {...control} name="breed" defaultValue={birdDefault} required disabled={disabled}>
                <option value="" disabled>
                  Choose…
                </option>
                {BIRD_TYPES.map((bird) => (
                  <option key={bird} value={bird}>
                    {bird}
                  </option>
                ))}
                {legacyBird && <option value={values.breed}>{`${values.breed} (no longer listed)`}</option>}
              </Select>
            )}
          </Field>
        ) : (
          <Field key="breed" label="Breed" hint="Optional" error={e.breed}>
            {(control) => (
              <Input
                {...control}
                name="breed"
                defaultValue={startedAsBird ? "" : values.breed}
                maxLength={PET_LIMITS.breed}
                autoComplete="off"
                disabled={disabled}
              />
            )}
          </Field>
        )}
        <Field label="Sex" error={e.sex}>
          {(control) => (
            <Select {...control} name="sex" defaultValue={values.sex} disabled={disabled}>
              {SEXES.map((sex) => (
                <option key={sex} value={sex}>
                  {sex === "unknown" ? "Unknown" : sexLabel(sex)}
                </option>
              ))}
            </Select>
          )}
        </Field>
        <Field label="Size" error={e.size}>
          {(control) => (
            <Select {...control} name="size" defaultValue={values.size} disabled={disabled}>
              {SIZES.map((size) => (
                <option key={size} value={size}>
                  {size === "unknown" ? "Unknown" : sizeLabel(size)}
                </option>
              ))}
            </Select>
          )}
        </Field>
      </div>
      <fieldset
        className="m-0 grid gap-1.5 border-0 p-0"
        aria-describedby={e.age_months ? "age-hint age-error" : "age-hint"}
      >
        <legend className="mb-1.5 p-0 text-small font-bold">Age</legend>
        <div className="grid grid-cols-2 gap-3 sm:max-w-sm">
          <label className="grid gap-1 text-small font-semibold text-ink-2">
            Years
            <Input
              name="age_years"
              defaultValue={values.ageYears}
              inputMode="numeric"
              pattern="[0-9]*"
              aria-invalid={e.age_months ? true : undefined}
              disabled={disabled}
            />
          </label>
          <label className="grid gap-1 text-small font-semibold text-ink-2">
            Months
            <Input
              name="age_months"
              defaultValue={values.ageMonths}
              inputMode="numeric"
              pattern="[0-9]*"
              aria-invalid={e.age_months ? true : undefined}
              disabled={disabled}
            />
          </label>
        </div>
        <p id="age-hint" className="m-0 text-small text-ink-2">
          {ageHint}
        </p>
        {e.age_months && (
          <p id="age-error" className="m-0 text-small font-bold text-red">
            {e.age_months}
          </p>
        )}
      </fieldset>
      <Field label="Spayed or neutered" error={e.spay_neuter_status}>
        {(control) => (
          <Select
            {...control}
            name="spay_neuter_status"
            defaultValue={values.spayNeuter}
            disabled={disabled}
            className="sm:max-w-sm"
          >
            {SPAY_NEUTER.map((status) => (
              <option key={status} value={status}>
                {SPAY_LABELS[status]}
              </option>
            ))}
          </Select>
        )}
      </Field>
      <Field label="Description" hint="Optional. What adopters should know first." error={e.description}>
        {(control) => (
          <Textarea
            {...control}
            name="description"
            defaultValue={values.description}
            maxLength={PET_LIMITS.description}
            rows={5}
            disabled={disabled}
          />
        )}
      </Field>
      <Field label="Temperament" hint="Optional" error={e.temperament}>
        {(control) => (
          <Textarea
            {...control}
            name="temperament"
            defaultValue={values.temperament}
            maxLength={PET_LIMITS.temperament}
            rows={3}
            disabled={disabled}
          />
        )}
      </Field>
      <Field label="Medical conditions" hint="Optional. Shown publicly on the pet’s page." error={e.medical_conditions}>
        {(control) => (
          <Textarea
            {...control}
            name="medical_conditions"
            defaultValue={values.medicalConditions}
            maxLength={PET_LIMITS.medicalConditions}
            rows={3}
            disabled={disabled}
          />
        )}
      </Field>
    </div>
  );
}
