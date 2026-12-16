import type { ShelterProfileUpdate, ShelterRead } from "@/lib/api/types";
import type { FormErrors } from "@/lib/api/validation";

export const PHONE_PATTERN = /^\+?[0-9][0-9 -]{5,18}[0-9]$/;
export const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export const SHELTER_LIMITS = {
  displayName: 120,
  city: 80,
  address: 200,
  phone: 20,
  contactEmail: 254,
  description: 2000,
} as const;

export const PHONE_HINT = "Digits, spaces, + and - only, 7 to 20 characters.";

export type ShelterContactForm = {
  city: string;
  address: string;
  phone: string;
  contactEmail: string;
  description: string;
};

export function validPhone(value: string): boolean {
  const phone = value.trim();
  return phone.length >= 7 && phone.length <= SHELTER_LIMITS.phone && PHONE_PATTERN.test(phone);
}

export function validEmail(value: string): boolean {
  const email = value.trim();
  return email.length <= SHELTER_LIMITS.contactEmail && EMAIL_PATTERN.test(email);
}

export function validateShelterContact(errors: FormErrors, form: ShelterContactForm, prefix = ""): void {
  const set = (key: string, message: string) => {
    if (!errors.fields[prefix + key]) errors.fields[prefix + key] = message;
  };
  const check = (key: string, value: string, limit: number) => {
    if (value.trim() === "") set(key, "This field is required");
    else if (value.trim().length > limit) set(key, `Use ${limit} characters or fewer`);
  };
  check("city", form.city, SHELTER_LIMITS.city);
  check("address", form.address, SHELTER_LIMITS.address);
  check("phone", form.phone, SHELTER_LIMITS.phone);
  check("contact_email", form.contactEmail, SHELTER_LIMITS.contactEmail);
  if (form.phone.trim() && !validPhone(form.phone)) set("phone", `Enter a valid phone number. ${PHONE_HINT}`);
  if (form.contactEmail.trim() && !validEmail(form.contactEmail)) set("contact_email", "Enter a valid email address");
  if (form.description.trim().length > SHELTER_LIMITS.description) {
    set("description", `Use ${SHELTER_LIMITS.description} characters or fewer`);
  }
}

export function mapsUrl(address: string, city: string): string {
  return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${address}, ${city}`)}`;
}

export function telHref(phone: string): string {
  return `tel:${phone.replace(/[\s-]/g, "")}`;
}

export type ShelterProfileForm = ShelterContactForm & { displayName: string };

export function shelterProfileFormFrom(data: FormData): ShelterProfileForm {
  const text = (name: string) => {
    const value = data.get(name);
    return typeof value === "string" ? value : "";
  };
  return {
    displayName: text("display_name"),
    city: text("city"),
    address: text("address"),
    phone: text("phone"),
    contactEmail: text("contact_email"),
    description: text("description"),
  };
}

export function validateShelterProfile(form: ShelterProfileForm): FormErrors {
  const errors: FormErrors = { fields: {}, form: [] };
  const name = form.displayName.trim();
  if (name === "") errors.fields.display_name = "This field is required";
  else if (name.length > SHELTER_LIMITS.displayName) {
    errors.fields.display_name = `Use ${SHELTER_LIMITS.displayName} characters or fewer`;
  }
  validateShelterContact(errors, form);
  return errors;
}

export function buildShelterProfileUpdate(form: ShelterProfileForm): ShelterProfileUpdate {
  const description = form.description.trim();
  return {
    display_name: form.displayName.trim(),
    city: form.city.trim(),
    address: form.address.trim(),
    phone: form.phone.trim(),
    contact_email: form.contactEmail.trim(),
    description: description === "" ? null : description,
  };
}

export function shelterProfileIncomplete(shelter: ShelterRead | null): boolean {
  return shelter !== null && (!shelter.address || !shelter.contact_email || !shelter.phone);
}
