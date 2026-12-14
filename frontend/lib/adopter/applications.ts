import { ApiError } from "@/lib/api/request";
import type {
  AdoptionApplicationCreate,
  AdoptionApplicationRead,
  ApplicationStatus,
  HousingType,
} from "@/lib/api/types";
import { emptyFormErrors, validationErrors, type FormErrors } from "@/lib/api/validation";
import { classifyRequestError } from "@/lib/shelter/requests";

export const ANSWER_LIMIT = 2000;

export const HOUSING_OPTIONS: { value: HousingType; label: string }[] = [
  { value: "house", label: "House" },
  { value: "apartment", label: "Apartment" },
  { value: "other", label: "Other" },
];

export const GARDEN_OPTIONS = [
  { value: "yes", label: "Yes" },
  { value: "no", label: "No" },
  { value: "", label: "Not specified" },
] as const;

export type ApplicationValues = {
  housingType: string;
  hasGarden: string;
  otherPets: string;
  experience: string;
  message: string;
};

export const EMPTY_APPLICATION: ApplicationValues = {
  housingType: "",
  hasGarden: "",
  otherPets: "",
  experience: "",
  message: "",
};

const text = (form: FormData, key: string) => {
  const value = form.get(key);
  return typeof value === "string" ? value : "";
};

const optional = (value: string) => (value.trim() === "" ? null : value.trim());

export function applicationValuesFrom(form: FormData): ApplicationValues {
  return {
    housingType: text(form, "housing_type"),
    hasGarden: text(form, "has_garden"),
    otherPets: text(form, "other_pets"),
    experience: text(form, "experience"),
    message: text(form, "message"),
  };
}

export function validateApplication(values: ApplicationValues): FormErrors {
  const errors = emptyFormErrors();
  if (!HOUSING_OPTIONS.some((option) => option.value === values.housingType)) {
    errors.fields.housing_type = "Choose your type of home";
  }
  if (!["", "yes", "no"].includes(values.hasGarden)) errors.fields.has_garden = "Choose an option";
  for (const [key, value] of [
    ["other_pets", values.otherPets],
    ["experience", values.experience],
    ["message", values.message],
  ] as const) {
    if (value.trim().length > ANSWER_LIMIT) errors.fields[key] = "Use 2,000 characters or fewer";
  }
  return errors;
}

export function buildApplication(values: ApplicationValues): AdoptionApplicationCreate {
  return {
    housing_type: values.housingType as HousingType,
    has_garden: values.hasGarden === "" ? null : values.hasGarden === "yes",
    other_pets: optional(values.otherPets),
    experience: optional(values.experience),
    message: optional(values.message),
  };
}

const FORM_FIELDS = ["housing_type", "has_garden", "other_pets", "experience", "message"] as const;

export type AdopterFailure =
  | { kind: "invalid"; errors: FormErrors }
  | { kind: "conflict"; message: string }
  | { kind: "not-found" }
  | { kind: "signed-out" }
  | { kind: "onboarding" }
  | { kind: "message"; message: string };

export function adopterFailure(error: unknown, conflictMessage?: string): AdopterFailure {
  const invalid = validationErrors(error);
  if (invalid && Object.keys(invalid.fields).some((key) => (FORM_FIELDS as readonly string[]).includes(key))) {
    return { kind: "invalid", errors: invalid };
  }
  if (error instanceof ApiError && error.status === 409) {
    return { kind: "conflict", message: conflictMessage ?? error.message };
  }
  return classifyRequestError(error);
}

export const OPEN_STATUSES: readonly ApplicationStatus[] = ["pending", "approved"];

export function openApplicationFor(
  applications: readonly AdoptionApplicationRead[],
  petId: string,
): AdoptionApplicationRead | null {
  return applications.find((item) => item.pet.id === petId && OPEN_STATUSES.includes(item.status)) ?? null;
}

export function canWithdraw(application: AdoptionApplicationRead): boolean {
  if (application.status === "pending") return true;
  return application.status === "approved" && application.pet.status === "reserved";
}

export function withdrawWarning(application: AdoptionApplicationRead): string {
  return application.status === "approved"
    ? `Withdraw your approved application? ${application.pet.name}’s reservation will be released and other adopters will be able to apply.`
    : `Withdraw your application for ${application.pet.name}?`;
}

export function statusNote(application: AdoptionApplicationRead): string {
  const { status, pet } = application;
  if (status === "pending") return "The shelter is reviewing your application.";
  if (status === "approved" && pet.status === "adopted")
    return `Adoption complete: ${pet.name} is part of your family.`;
  if (status === "approved")
    return `The shelter approved your application and reserved ${pet.name} for you. They’ll contact you about next steps.`;
  if (status === "rejected") return "The shelter didn’t go ahead with this application.";
  return "You withdrew this application.";
}

export const DECISION_LABEL: Record<ApplicationStatus, string | null> = {
  pending: null,
  approved: "Approved",
  rejected: "Decided",
  withdrawn: "Withdrawn",
};

export function housingLabel(value: HousingType): string {
  return HOUSING_OPTIONS.find((option) => option.value === value)?.label ?? value;
}

export function gardenLabel(value: boolean | null): string {
  return value === null ? "Not specified" : value ? "Yes" : "No";
}
