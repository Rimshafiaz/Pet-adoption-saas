import { isUnauthenticated } from "@/lib/api/auth-errors";
import { ApiError } from "@/lib/api/request";
import type { OnboardingRequest, ShelterProfileIn, UserRole } from "@/lib/api/types";
import { emptyFormErrors, validationErrors, type FormErrors } from "@/lib/api/validation";

export const LIMITS = { displayName: 120, city: 80, phone: 30, description: 2000 } as const;

export const ALREADY_ONBOARDED = "User is already onboarded";
export const EMAIL_ALREADY_REGISTERED = "Email address is already registered";

export type OnboardingForm = {
  role: string;
  displayName: string;
  city: string;
  phone: string;
  description: string;
};

export function onboardingFormFrom(data: FormData): OnboardingForm {
  const text = (name: string) => {
    const value = data.get(name);
    return typeof value === "string" ? value : "";
  };
  return {
    role: text("role"),
    displayName: text("display_name"),
    city: text("city"),
    phone: text("phone"),
    description: text("description"),
  };
}

function isRole(value: string): value is UserRole {
  return value === "adopter" || value === "shelter";
}

export function validateOnboardingForm(form: OnboardingForm): FormErrors {
  const errors = emptyFormErrors();
  const required = (key: string, value: string) => {
    if (value.trim() === "") errors.fields[key] = "This field is required";
  };
  const max = (key: string, value: string, limit: number) => {
    if (value.trim().length > limit) errors.fields[key] = `Use ${limit} characters or fewer`;
  };

  if (!isRole(form.role)) errors.fields.role = "Choose an account type";
  required("display_name", form.displayName);
  max("display_name", form.displayName, LIMITS.displayName);
  if (form.role === "shelter") {
    required("shelter.city", form.city);
    max("shelter.city", form.city, LIMITS.city);
    max("shelter.phone", form.phone, LIMITS.phone);
    max("shelter.description", form.description, LIMITS.description);
  }
  return errors;
}

export function buildOnboardingRequest(form: OnboardingForm): OnboardingRequest {
  if (!isRole(form.role)) throw new Error("Invalid account type");
  const displayName = form.displayName.trim();
  if (form.role === "adopter") return { display_name: displayName, role: "adopter" };

  const shelter: ShelterProfileIn = { city: form.city.trim() };
  const phone = form.phone.trim();
  const description = form.description.trim();
  if (phone) shelter.phone = phone;
  if (description) shelter.description = description;
  return { display_name: displayName, role: "shelter", shelter };
}

export type OnboardingFailure =
  | { kind: "already-onboarded" }
  | { kind: "signed-out" }
  | { kind: "invalid"; errors: FormErrors }
  | { kind: "error"; message: string };

export function classifyOnboardingError(error: unknown): OnboardingFailure {
  if (isUnauthenticated(error)) return { kind: "signed-out" };
  const invalid = validationErrors(error);
  if (invalid) return { kind: "invalid", errors: invalid };
  if (error instanceof ApiError && error.status === 409) {
    if (error.detail === ALREADY_ONBOARDED) return { kind: "already-onboarded" };
    if (error.detail === EMAIL_ALREADY_REGISTERED) {
      return {
        kind: "error",
        message: "This email address is already linked to another profile. Log in with that account instead.",
      };
    }
  }
  if (error instanceof ApiError) return { kind: "error", message: error.message };
  return { kind: "error", message: "Something went wrong. Please try again." };
}
