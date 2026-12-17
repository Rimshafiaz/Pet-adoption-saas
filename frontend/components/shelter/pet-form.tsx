"use client";

import { useLayoutEffect, useRef, useState, type FormEvent, type ReactNode } from "react";

import { FormErrorList } from "@/components/account/profile-fields";
import { Button } from "@/components/ui/button";
import { validationErrors, emptyFormErrors, hasFormErrors, type FormErrors } from "@/lib/api/validation";
import { petFormFrom, validatePetForm, type PetFormValues } from "@/lib/shelter/pet-form";
import { classifyRequestError } from "@/lib/shelter/requests";

import { PetFormFields } from "./pet-form-fields";

export type SubmitResult = { navigating: true } | { message: string };

export function PetForm({
  initial,
  submitLabel,
  pendingLabel,
  disabled = false,
  onSubmit,
  onSignedOut,
  footer,
}: {
  initial: PetFormValues;
  submitLabel: string;
  pendingLabel: string;
  disabled?: boolean;
  onSubmit: (values: PetFormValues) => Promise<SubmitResult>;
  onSignedOut: () => void;
  footer?: ReactNode;
}) {
  const [errors, setErrors] = useState<FormErrors>(emptyFormErrors());
  const [pending, setPending] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const form = useRef<HTMLFormElement>(null);
  const navigated = useRef(false);
  const [generation, setGeneration] = useState(0);

  useLayoutEffect(
    () => () => {
      if (!navigated.current) return;
      navigated.current = false;
      form.current?.reset();
      setGeneration((value) => value + 1);
      setErrors(emptyFormErrors());
      setNotice(null);
      setPending(false);
    },
    [],
  );

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending || disabled) return;
    setNotice(null);
    const values = petFormFrom(new FormData(event.currentTarget));
    const nextErrors = validatePetForm(values, initial);
    setErrors(nextErrors);
    if (hasFormErrors(nextErrors)) {
      event.currentTarget.querySelector<HTMLElement>("[aria-invalid=true]")?.focus();
      return;
    }
    setPending(true);
    try {
      const result = await onSubmit(values);
      if ("navigating" in result) {
        navigated.current = true;
        return;
      }
      setNotice(result.message);
    } catch (error) {
      const invalid = validationErrors(error);
      if (invalid) {
        setErrors(invalid);
      } else {
        const failure = classifyRequestError(error);
        if (failure.kind === "signed-out") return onSignedOut();
        setErrors({
          fields: {},
          form: [failure.kind === "message" ? failure.message : "This pet is no longer available to edit."],
        });
      }
    }
    setPending(false);
  }

  return (
    <form ref={form} onSubmit={handleSubmit} noValidate className="grid gap-5">
      <PetFormFields key={generation} values={initial} errors={errors} disabled={pending || disabled} />
      <FormErrorList errors={errors.form} />
      <div className="flex flex-wrap items-center gap-3">
        <Button type="submit" variant="primary" disabled={pending || disabled}>
          {pending ? pendingLabel : submitLabel}
        </Button>
        {footer}
        {notice && (
          <p role="status" className="m-0 font-bold text-sage-ink">
            {notice}
          </p>
        )}
      </div>
    </form>
  );
}
