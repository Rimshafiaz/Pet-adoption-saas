import type { ReactNode } from "react";

import { Field, Input, Textarea } from "@/components/ui/field";
import { PHONE_HINT } from "@/lib/account/shelter-profile";
import {
  ANSWER_LIMIT,
  CITY_LIMIT,
  GARDEN_OPTIONS,
  HOUSING_OPTIONS,
  PHONE_LIMIT,
} from "@/lib/adopter/applications";
import type { FormErrors } from "@/lib/api/validation";

const OPTION =
  "flex min-h-12 cursor-pointer items-center gap-3 rounded-control border-[1.5px] border-rule-input bg-paper px-4 text-base font-bold hover:border-rule-input-hover has-checked:border-ink has-checked:bg-yellow-tint has-checked:shadow-lip has-focus-visible:shadow-focus-ring has-disabled:cursor-not-allowed has-disabled:opacity-50";
const RADIO = "size-5 shrink-0 accent-ink focus-visible:outline-none";

function Choice({
  name,
  legend,
  options,
  error,
  disabled,
  required = false,
  defaultValue,
}: {
  name: string;
  legend: ReactNode;
  options: readonly { value: string; label: string }[];
  error?: string;
  disabled: boolean;
  required?: boolean;
  defaultValue?: string;
}) {
  const errorId = `${name}-error`;
  return (
    <fieldset
      className="m-0 grid gap-2.5 border-0 p-0"
      aria-describedby={error ? errorId : undefined}
      aria-invalid={error ? true : undefined}
    >
      <legend className="mb-3 p-0 font-display text-question font-extrabold tracking-[-0.01em]">{legend}</legend>
      <div className="flex flex-wrap gap-2.5">
        {options.map((option) => (
          <label key={option.value} className={OPTION}>
            <input
              type="radio"
              name={name}
              value={option.value}
              defaultChecked={defaultValue === option.value}
              required={required}
              disabled={disabled}
              className={RADIO}
            />
            {option.label}
          </label>
        ))}
      </div>
      {error && (
        <p id={errorId} className="m-0 text-meta font-bold text-red">
          {error}
        </p>
      )}
    </fieldset>
  );
}

function optional(text: string) {
  return (
    <>
      {text} <span className="font-body text-base font-normal tracking-normal text-ink-2">(optional)</span>
    </>
  );
}

export function ApplicationFields({ errors, disabled }: { errors: FormErrors; disabled: boolean }) {
  const e = errors.fields;
  const text = (name: string, label: ReactNode, hint: string, required: boolean, className?: string) => (
    <Field label={label} hint={hint} error={e[name]} size="large" className={className}>
      {(control) => (
        <Textarea
          {...control}
          name={name}
          rows={4}
          maxLength={ANSWER_LIMIT}
          required={required}
          disabled={disabled}
          className="min-h-32"
        />
      )}
    </Field>
  );
  return (
    <div className="grid gap-x-12 gap-y-[clamp(1.75rem,1.5rem+1vw,2.5rem)] lg:grid-cols-2">
      <Choice
        name="housing_type"
        legend="What kind of home do you live in?"
        options={HOUSING_OPTIONS}
        error={e.housing_type}
        disabled={disabled}
        required
      />
      <Choice
        name="has_garden"
        legend="Do you have a garden?"
        options={GARDEN_OPTIONS}
        error={e.has_garden}
        disabled={disabled}
        required
      />
      <Field label="Your city" error={e.city} size="large">
        {(control) => (
          <Input
            {...control}
            name="city"
            required
            maxLength={CITY_LIMIT}
            autoComplete="address-level2"
            disabled={disabled}
          />
        )}
      </Field>
      <Field label="Contact phone" hint={PHONE_HINT} error={e.contact_phone} size="large">
        {(control) => (
          <Input
            {...control}
            name="contact_phone"
            type="tel"
            required
            maxLength={PHONE_LIMIT}
            autoComplete="tel"
            disabled={disabled}
          />
        )}
      </Field>
      <p className="m-0 -mt-3 text-meta text-ink-2 lg:col-span-2">
        Your city and phone number are shared only with this pet&rsquo;s shelter, so they can arrange a visit.
      </p>
      {text("other_pets", "Other pets", "Tell the shelter about any pets you already have, or write “None”.", true)}
      {text("experience", "Experience", "Have you cared for a pet like this before?", true)}
      {text("message", optional("Message to the shelter"), "Anything else the shelter should know.", false, "lg:col-span-2")}
    </div>
  );
}
