import { Field, Textarea } from "@/components/ui/field";
import { ANSWER_LIMIT, GARDEN_OPTIONS, HOUSING_OPTIONS } from "@/lib/adopter/applications";
import type { FormErrors } from "@/lib/api/validation";

const OPTION =
  "flex min-h-11 cursor-pointer items-center gap-2.5 rounded-control border-[1.5px] border-rule-input bg-paper px-3.5 font-bold hover:border-rule-input-hover has-checked:border-ink has-checked:bg-yellow-tint has-focus-visible:shadow-focus-ring has-disabled:cursor-not-allowed has-disabled:opacity-50";
const RADIO = "size-4 shrink-0 accent-ink focus-visible:outline-none";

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
  legend: string;
  options: readonly { value: string; label: string }[];
  error?: string;
  disabled: boolean;
  required?: boolean;
  defaultValue?: string;
}) {
  const errorId = `${name}-error`;
  return (
    <fieldset
      className="m-0 grid gap-2 border-0 p-0"
      aria-describedby={error ? errorId : undefined}
      aria-invalid={error ? true : undefined}
    >
      <legend className="mb-1.5 p-0 text-sm font-bold">{legend}</legend>
      <div className="flex flex-wrap gap-2">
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
        <p id={errorId} className="m-0 text-[13px] font-bold text-red">
          {error}
        </p>
      )}
    </fieldset>
  );
}

export function ApplicationFields({ errors, disabled }: { errors: FormErrors; disabled: boolean }) {
  const e = errors.fields;
  const text = (name: string, label: string, hint: string) => (
    <Field label={label} hint={hint} error={e[name]}>
      {(control) => <Textarea {...control} name={name} rows={4} maxLength={ANSWER_LIMIT} disabled={disabled} />}
    </Field>
  );
  return (
    <div className="grid gap-5">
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
        legend="Do you have a garden? (optional)"
        options={GARDEN_OPTIONS}
        error={e.has_garden}
        disabled={disabled}
        defaultValue=""
      />
      {text("other_pets", "Other pets (optional)", "Tell the shelter about any pets you already have.")}
      {text("experience", "Experience (optional)", "Have you cared for a pet like this before?")}
      {text("message", "Message to the shelter (optional)", "Anything else the shelter should know.")}
    </div>
  );
}
