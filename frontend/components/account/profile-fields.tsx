"use client";

import { useState } from "react";

import { Field, Input, Textarea } from "@/components/ui/field";
import { LIMITS } from "@/lib/account/onboarding";
import { PHONE_HINT, SHELTER_LIMITS } from "@/lib/account/shelter-profile";
import type { ShelterRead } from "@/lib/api/types";
import type { FormErrors } from "@/lib/api/validation";

const ROLES = [
  { value: "adopter", title: "I want to adopt", text: "Browse pets, save favourites and apply." },
  { value: "shelter", title: "I run a shelter", text: "List pets, keep health records and review applications." },
] as const;

export function ProfileFields({
  errors,
  disabled = false,
  defaultRole = "",
}: {
  errors: FormErrors;
  disabled?: boolean;
  defaultRole?: string;
}) {
  const [role, setRole] = useState(defaultRole);
  const roleError = errors.fields.role;
  const isShelter = role === "shelter";

  return (
    <>
      <fieldset className="m-0 grid gap-2 border-0 p-0" aria-describedby={roleError ? "role-error" : undefined}>
        <legend className="mb-1.5 p-0 text-small font-bold">Account type</legend>
        <div className="grid gap-2 sm:grid-cols-2">
          {ROLES.map((option) => (
            <label
              key={option.value}
              className="flex cursor-pointer items-start gap-3 rounded-control border-[1.5px] border-rule-input bg-paper p-3.5 hover:border-rule-input-hover has-checked:border-ink has-checked:bg-yellow-tint has-focus-visible:shadow-focus-ring has-disabled:cursor-not-allowed has-disabled:opacity-50"
            >
              <input
                type="radio"
                name="role"
                value={option.value}
                checked={role === option.value}
                onChange={() => setRole(option.value)}
                disabled={disabled}
                required
                className="mt-1 size-4 shrink-0 accent-ink focus-visible:outline-none"
              />
              <span className="grid gap-0.5">
                <span className="font-bold">{option.title}</span>
                <span className="text-small text-ink-2">{option.text}</span>
              </span>
            </label>
          ))}
        </div>
        {roleError && (
          <p id="role-error" className="m-0 text-small font-bold text-red">
            {roleError}
          </p>
        )}
      </fieldset>

      <Field
        label={isShelter ? "Shelter name" : "Your name"}
        hint={isShelter ? "Shown to adopters on your pet listings." : undefined}
        error={errors.fields.display_name}
      >
        {(control) => (
          <Input
            {...control}
            name="display_name"
            required
            maxLength={LIMITS.displayName}
            autoComplete={isShelter ? "organization" : "name"}
            disabled={disabled}
          />
        )}
      </Field>

      {isShelter && <ShelterContactFields errors={errors} disabled={disabled} prefix="shelter." />}
    </>
  );
}

export function FormErrorList({ errors }: { errors: string[] }) {
  if (errors.length === 0) return null;
  return (
    <div role="alert" className="rounded-control bg-red-tint px-4 py-3 text-small font-bold text-red">
      {errors.map((message) => (
        <p key={message} className="m-0">
          {message}
        </p>
      ))}
    </div>
  );
}

export function ShelterContactFields({
  errors,
  disabled = false,
  prefix = "",
  defaults,
}: {
  errors: FormErrors;
  disabled?: boolean;
  prefix?: string;
  defaults?: ShelterRead | null;
}) {
  const error = (key: string) => errors.fields[prefix + key];
  return (
    <>
      <p className="m-0 rounded-control bg-sand px-4 py-3 text-small text-ink">
        <strong>Shown publicly:</strong> your shelter name, city, address, contact phone and contact email appear on
        every pet you list, so adopters can reach you. Use a shelter phone and email, not your sign-in email.
      </p>
      <div className="grid gap-5 sm:grid-cols-2">
        <Field label="City" error={error("city")}>
          {(control) => (
            <Input
              {...control}
              name="city"
              required
              maxLength={SHELTER_LIMITS.city}
              autoComplete="address-level2"
              defaultValue={defaults?.city ?? ""}
              disabled={disabled}
            />
          )}
        </Field>
        <Field label="Contact phone" hint={PHONE_HINT} error={error("phone")}>
          {(control) => (
            <Input
              {...control}
              name="phone"
              type="tel"
              required
              maxLength={SHELTER_LIMITS.phone}
              autoComplete="tel"
              defaultValue={defaults?.phone ?? ""}
              disabled={disabled}
            />
          )}
        </Field>
      </div>
      <Field label="Street address" error={error("address")}>
        {(control) => (
          <Input
            {...control}
            name="address"
            required
            maxLength={SHELTER_LIMITS.address}
            autoComplete="street-address"
            defaultValue={defaults?.address ?? ""}
            disabled={disabled}
          />
        )}
      </Field>
      <Field label="Contact email" error={error("contact_email")}>
        {(control) => (
          <Input
            {...control}
            name="contact_email"
            type="email"
            required
            maxLength={SHELTER_LIMITS.contactEmail}
            autoComplete="off"
            defaultValue={defaults?.contact_email ?? ""}
            disabled={disabled}
          />
        )}
      </Field>
      <Field label="About your shelter (optional)" error={error("description")}>
        {(control) => (
          <Textarea
            {...control}
            name="description"
            maxLength={SHELTER_LIMITS.description}
            defaultValue={defaults?.description ?? ""}
            disabled={disabled}
          />
        )}
      </Field>
    </>
  );
}
