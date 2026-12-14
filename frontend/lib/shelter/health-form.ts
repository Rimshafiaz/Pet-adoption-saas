import type {
  CheckupCreate,
  CheckupRead,
  CheckupUpdate,
  VaccinationCreate,
  VaccinationRead,
  VaccinationUpdate,
} from "@/lib/api/types";
import { ApiError } from "@/lib/api/request";
import { emptyFormErrors, validationErrors, type FormErrors } from "@/lib/api/validation";
import { classifyRequestError } from "@/lib/shelter/requests";

export const HEALTH_LIMITS = { name: 120, notes: 5000 } as const;

export type VaccinationValues = {
  vaccineName: string;
  administeredOn: string;
  nextDueOn: string;
  administeredBy: string;
};

export type CheckupValues = {
  checkupDate: string;
  nextCheckupDate: string;
  vetName: string;
  weightKg: string;
  vetNotes: string;
};

export const EMPTY_VACCINATION: VaccinationValues = {
  vaccineName: "",
  administeredOn: "",
  nextDueOn: "",
  administeredBy: "",
};
export const EMPTY_CHECKUP: CheckupValues = {
  checkupDate: "",
  nextCheckupDate: "",
  vetName: "",
  weightKg: "",
  vetNotes: "",
};

export function localToday(now: Date): string {
  const pad = (value: number) => String(value).padStart(2, "0");
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
}

export function isIsoDate(value: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const date = new Date(`${value}T00:00:00Z`);
  return !Number.isNaN(date.getTime()) && date.toISOString().slice(0, 10) === value;
}

const text = (form: FormData, key: string) => {
  const value = form.get(key);
  return typeof value === "string" ? value : "";
};

const optional = (value: string) => (value.trim() === "" ? null : value.trim());

export function vaccinationValuesFrom(form: FormData): VaccinationValues {
  return {
    vaccineName: text(form, "vaccine_name"),
    administeredOn: text(form, "administered_on"),
    nextDueOn: text(form, "next_due_on"),
    administeredBy: text(form, "administered_by"),
  };
}

export function checkupValuesFrom(form: FormData): CheckupValues {
  return {
    checkupDate: text(form, "checkup_date"),
    nextCheckupDate: text(form, "next_checkup_date"),
    vetName: text(form, "vet_name"),
    weightKg: text(form, "weight_kg"),
    vetNotes: text(form, "vet_notes"),
  };
}

export function vaccinationValuesFromRecord(record: VaccinationRead): VaccinationValues {
  return {
    vaccineName: record.vaccine_name,
    administeredOn: record.administered_on,
    nextDueOn: record.next_due_on ?? "",
    administeredBy: record.administered_by ?? "",
  };
}

export function checkupValuesFromRecord(record: CheckupRead): CheckupValues {
  return {
    checkupDate: record.checkup_date,
    nextCheckupDate: record.next_checkup_date ?? "",
    vetName: record.vet_name ?? "",
    weightKg: record.weight_kg === null ? "" : String(Number(record.weight_kg)),
    vetNotes: record.vet_notes ?? "",
  };
}

function checkPastDate(errors: FormErrors, key: string, value: string, today: string, label: string) {
  if (value.trim() === "") errors.fields[key] = `Enter the ${label}`;
  else if (!isIsoDate(value)) errors.fields[key] = "Enter a valid date";
  else if (value > today) errors.fields[key] = "This date can’t be in the future";
}

function checkLaterDate(errors: FormErrors, key: string, value: string, earlier: string, message: string) {
  if (value.trim() === "") return;
  if (!isIsoDate(value)) errors.fields[key] = "Enter a valid date";
  else if (isIsoDate(earlier) && value < earlier) errors.fields[key] = message;
}

function checkLength(errors: FormErrors, key: string, value: string, max: number) {
  if (value.trim().length > max) errors.fields[key] = `Use ${max.toLocaleString("en-GB")} characters or fewer`;
}

export function weightProblem(value: string): string | null {
  const trimmed = value.trim();
  if (trimmed === "") return null;
  if (!/^(\d+(\.\d*)?|\.\d+)$/.test(trimmed)) return "Enter the weight in kg as a number, for example 12.5";
  if (Number(trimmed) <= 0) return "Weight must be more than 0 kg";
  if ((trimmed.split(".")[1] ?? "").length > 2) return "Use at most 2 decimal places";
  if (Number(trimmed) >= 1000) return "Weight must be less than 1,000 kg";
  return null;
}

export function validateVaccination(values: VaccinationValues, today: string): FormErrors {
  const errors = emptyFormErrors();
  if (values.vaccineName.trim() === "") errors.fields.vaccine_name = "Enter the vaccine name";
  checkLength(errors, "vaccine_name", values.vaccineName, HEALTH_LIMITS.name);
  checkPastDate(errors, "administered_on", values.administeredOn, today, "date it was given");
  checkLaterDate(errors, "next_due_on", values.nextDueOn, values.administeredOn, "Must be on or after the date given");
  checkLength(errors, "administered_by", values.administeredBy, HEALTH_LIMITS.name);
  return errors;
}

export function validateCheckup(values: CheckupValues, today: string): FormErrors {
  const errors = emptyFormErrors();
  checkPastDate(errors, "checkup_date", values.checkupDate, today, "checkup date");
  checkLaterDate(
    errors,
    "next_checkup_date",
    values.nextCheckupDate,
    values.checkupDate,
    "Must be on or after the checkup date",
  );
  checkLength(errors, "vet_name", values.vetName, HEALTH_LIMITS.name);
  const weight = weightProblem(values.weightKg);
  if (weight) errors.fields.weight_kg = weight;
  checkLength(errors, "vet_notes", values.vetNotes, HEALTH_LIMITS.notes);
  return errors;
}

export function buildVaccinationCreate(values: VaccinationValues): VaccinationCreate {
  return {
    vaccine_name: values.vaccineName.trim(),
    administered_on: values.administeredOn,
    next_due_on: optional(values.nextDueOn),
    administered_by: optional(values.administeredBy),
  };
}

export function buildCheckupCreate(values: CheckupValues): CheckupCreate {
  const weight = optional(values.weightKg);
  return {
    checkup_date: values.checkupDate,
    next_checkup_date: optional(values.nextCheckupDate),
    vet_name: optional(values.vetName),
    weight_kg: weight === null ? null : String(Number(weight)),
    vet_notes: optional(values.vetNotes),
  };
}

export function buildVaccinationUpdate(values: VaccinationValues, record: VaccinationRead): VaccinationUpdate {
  const next = buildVaccinationCreate(values);
  const changes: VaccinationUpdate = {};
  if (next.vaccine_name !== record.vaccine_name) changes.vaccine_name = next.vaccine_name;
  if (next.administered_on !== record.administered_on) changes.administered_on = next.administered_on;
  if (next.next_due_on !== record.next_due_on) changes.next_due_on = next.next_due_on;
  if (next.administered_by !== record.administered_by) changes.administered_by = next.administered_by;
  return changes;
}

export function buildCheckupUpdate(values: CheckupValues, record: CheckupRead): CheckupUpdate {
  const next = buildCheckupCreate(values);
  const changes: CheckupUpdate = {};
  if (next.checkup_date !== record.checkup_date) changes.checkup_date = next.checkup_date;
  if (next.next_checkup_date !== record.next_checkup_date) changes.next_checkup_date = next.next_checkup_date;
  if (next.vet_name !== record.vet_name) changes.vet_name = next.vet_name;
  const sameWeight =
    next.weight_kg === null || record.weight_kg === null
      ? next.weight_kg === record.weight_kg
      : Number(next.weight_kg) === Number(record.weight_kg);
  if (!sameWeight) changes.weight_kg = next.weight_kg;
  if (next.vet_notes !== record.vet_notes) changes.vet_notes = next.vet_notes;
  return changes;
}

const RULE_MESSAGES: [RegExp, string][] = [
  [/cannot be in the future/, "This date can’t be in the future"],
  [/^next_due_on cannot be before/, "Must be on or after the date given"],
  [/^next_checkup_date cannot be before/, "Must be on or after the checkup date"],
];

const HEALTH_FIELDS = [
  "vaccine_name",
  "administered_on",
  "next_due_on",
  "administered_by",
  "checkup_date",
  "next_checkup_date",
  "vet_name",
  "weight_kg",
  "vet_notes",
];

function friendly(message: string): string {
  return RULE_MESSAGES.find(([pattern]) => pattern.test(message))?.[1] ?? message;
}

export function healthValidationErrors(error: unknown): FormErrors | null {
  const raw = validationErrors(error);
  if (!raw) return null;
  const errors = emptyFormErrors();
  for (const [key, message] of Object.entries(raw.fields)) errors.fields[key] = friendly(message);
  for (const message of raw.form) {
    const field = HEALTH_FIELDS.find((name) => message.startsWith(`${name} `));
    if (field && !(field in errors.fields)) errors.fields[field] = friendly(message);
    else if (!field) errors.form.push(message);
  }
  return errors;
}

export type HealthFailure =
  | { kind: "invalid"; errors: FormErrors }
  | { kind: "locked" }
  | { kind: "gone" }
  | { kind: "signed-out" }
  | { kind: "onboarding" }
  | { kind: "message"; message: string };

export const LOCKED_MESSAGE = "This pet has been adopted or archived, so its health records can no longer be changed.";
export const GONE_MESSAGE = "That record no longer exists. The list has been refreshed.";

export function healthFailure(error: unknown): HealthFailure {
  const invalid = healthValidationErrors(error);
  if (invalid) return { kind: "invalid", errors: invalid };
  if (error instanceof ApiError && error.status === 409) return { kind: "locked" };
  const failure = classifyRequestError(error);
  if (failure.kind === "not-found") return { kind: "gone" };
  return failure;
}
