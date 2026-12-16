"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";

import { FormErrorList, ShelterContactFields } from "@/components/account/profile-fields";
import { Button } from "@/components/ui/button";
import { Field, Input } from "@/components/ui/field";
import {
  SHELTER_LIMITS,
  buildShelterProfileUpdate,
  shelterProfileFormFrom,
  validateShelterProfile,
} from "@/lib/account/shelter-profile";
import { isUnauthenticated } from "@/lib/api/auth-errors";
import { api } from "@/lib/api/client";
import { ApiError } from "@/lib/api/request";
import type { UserRead } from "@/lib/api/types";
import { emptyFormErrors, hasFormErrors, validationErrors, type FormErrors } from "@/lib/api/validation";

export function ShelterDetailsForm({
  user,
  onSaved,
  onCancel,
}: {
  user: UserRead;
  onSaved: (user: UserRead) => void;
  onCancel: () => void;
}) {
  const [errors, setErrors] = useState<FormErrors>(emptyFormErrors);
  const [pending, setPending] = useState(false);
  const formRef = useRef<HTMLFormElement>(null);

  useEffect(() => {
    if (pending || !hasFormErrors(errors)) return;
    formRef.current?.querySelector<HTMLElement>("[aria-invalid=true]")?.focus();
  }, [errors, pending]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = shelterProfileFormFrom(new FormData(event.currentTarget));
    const invalid = validateShelterProfile(form);
    setErrors(invalid);
    if (hasFormErrors(invalid)) return;
    setPending(true);
    try {
      onSaved(await api.updateShelterProfile(buildShelterProfileUpdate(form)));
    } catch (error) {
      setErrors(saveErrors(error));
      setPending(false);
    }
  }

  return (
    <form ref={formRef} noValidate onSubmit={submit} className="grid gap-5" aria-label="Edit shelter details">
      <FormErrorList errors={errors.form} />
      <Field
        label="Shelter name"
        hint="Changing the name doesn't change your sign-in or account."
        error={errors.fields.display_name}
      >
        {(control) => (
          <Input
            {...control}
            name="display_name"
            required
            maxLength={SHELTER_LIMITS.displayName}
            autoComplete="organization"
            defaultValue={user.display_name}
            disabled={pending}
          />
        )}
      </Field>
      <ShelterContactFields errors={errors} disabled={pending} defaults={user.shelter} />
      <div className="flex flex-wrap gap-3">
        <Button type="submit" variant="primary" disabled={pending}>
          {pending ? "Saving…" : "Save details"}
        </Button>
        <Button variant="secondary" onClick={onCancel} disabled={pending}>
          Cancel
        </Button>
      </div>
    </form>
  );
}

function saveErrors(error: unknown): FormErrors {
  const fields = validationErrors(error);
  if (fields) return fields;
  const errors = emptyFormErrors();
  if (isUnauthenticated(error)) errors.form.push("Your session has ended. Log in again to save your details.");
  else if (error instanceof ApiError && error.status !== 0) errors.form.push(error.message);
  else errors.form.push("We couldn't save your details. Check your connection and try again.");
  return errors;
}
