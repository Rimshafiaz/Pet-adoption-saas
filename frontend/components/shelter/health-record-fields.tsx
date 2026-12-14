import { Field, Input, Textarea } from "@/components/ui/field";
import type { FormErrors } from "@/lib/api/validation";
import { HEALTH_LIMITS, type CheckupValues, type VaccinationValues } from "@/lib/shelter/health-form";

type FieldsProps<T> = { values: T; errors: FormErrors; disabled: boolean; today: string };

export function VaccinationFields({ values, errors, disabled, today }: FieldsProps<VaccinationValues>) {
  const e = errors.fields;
  return (
    <div className="grid gap-4 sm:grid-cols-2">
      <Field label="Vaccine" error={e.vaccine_name} className="sm:col-span-2">
        {(control) => (
          <Input
            {...control}
            name="vaccine_name"
            defaultValue={values.vaccineName}
            maxLength={HEALTH_LIMITS.name}
            autoComplete="off"
            required
            disabled={disabled}
          />
        )}
      </Field>
      <Field label="Date given" error={e.administered_on}>
        {(control) => (
          <Input
            {...control}
            type="date"
            name="administered_on"
            defaultValue={values.administeredOn}
            max={today}
            required
            disabled={disabled}
          />
        )}
      </Field>
      <Field label="Next due (optional)" error={e.next_due_on}>
        {(control) => (
          <Input {...control} type="date" name="next_due_on" defaultValue={values.nextDueOn} disabled={disabled} />
        )}
      </Field>
      <Field label="Given by (optional)" error={e.administered_by} className="sm:col-span-2">
        {(control) => (
          <Input
            {...control}
            name="administered_by"
            defaultValue={values.administeredBy}
            maxLength={HEALTH_LIMITS.name}
            autoComplete="off"
            disabled={disabled}
          />
        )}
      </Field>
    </div>
  );
}

export function CheckupFields({ values, errors, disabled, today }: FieldsProps<CheckupValues>) {
  const e = errors.fields;
  return (
    <div className="grid gap-4 sm:grid-cols-2">
      <Field label="Checkup date" error={e.checkup_date}>
        {(control) => (
          <Input
            {...control}
            type="date"
            name="checkup_date"
            defaultValue={values.checkupDate}
            max={today}
            required
            disabled={disabled}
          />
        )}
      </Field>
      <Field label="Next checkup (optional)" error={e.next_checkup_date}>
        {(control) => (
          <Input
            {...control}
            type="date"
            name="next_checkup_date"
            defaultValue={values.nextCheckupDate}
            disabled={disabled}
          />
        )}
      </Field>
      <Field label="Vet (optional)" error={e.vet_name}>
        {(control) => (
          <Input
            {...control}
            name="vet_name"
            defaultValue={values.vetName}
            maxLength={HEALTH_LIMITS.name}
            autoComplete="off"
            disabled={disabled}
          />
        )}
      </Field>
      <Field label="Weight in kg (optional)" error={e.weight_kg}>
        {(control) => (
          <Input
            {...control}
            name="weight_kg"
            inputMode="decimal"
            defaultValue={values.weightKg}
            autoComplete="off"
            disabled={disabled}
          />
        )}
      </Field>
      <Field label="Vet notes (optional)" error={e.vet_notes} className="sm:col-span-2">
        {(control) => (
          <Textarea
            {...control}
            name="vet_notes"
            rows={3}
            defaultValue={values.vetNotes}
            maxLength={HEALTH_LIMITS.notes}
            disabled={disabled}
          />
        )}
      </Field>
    </div>
  );
}
