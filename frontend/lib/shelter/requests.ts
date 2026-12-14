import { isUnauthenticated, needsOnboarding } from "@/lib/api/auth-errors";
import { ApiError } from "@/lib/api/request";

export type RequestFailure =
  { kind: "signed-out" } | { kind: "onboarding" } | { kind: "not-found" } | { kind: "message"; message: string };

export function classifyRequestError(error: unknown): RequestFailure {
  if (isUnauthenticated(error)) return { kind: "signed-out" };
  if (needsOnboarding(error)) return { kind: "onboarding" };
  if (error instanceof ApiError) {
    if (error.status === 404 || error.status === 422) return { kind: "not-found" };
    if (error.status === 0)
      return { kind: "message", message: "Couldn’t reach the server. Check your connection and try again." };
    if (error.status >= 500) return { kind: "message", message: "The server had a problem. Try again in a moment." };
    return { kind: "message", message: error.message };
  }
  return { kind: "message", message: "Something went wrong. Try again." };
}

export const SHELTER_PAGE_SIZE = 20;
export const SHELTER_STATUSES = ["available", "reserved", "adopted", "archived"] as const;
export type ShelterStatusFilter = (typeof SHELTER_STATUSES)[number] | null;

export function parseShelterStatus(value: string | null): ShelterStatusFilter {
  return value !== null && (SHELTER_STATUSES as readonly string[]).includes(value)
    ? (value as ShelterStatusFilter)
    : null;
}

export function parseShelterPage(value: string | null): number {
  if (value === null || !/^\d{1,5}$/.test(value)) return 1;
  return Math.max(1, Number(value));
}

export function shelterPetsHref(status: ShelterStatusFilter, page = 1): string {
  const search = new URLSearchParams();
  if (status) search.set("status", status);
  if (page > 1) search.set("page", String(page));
  const query = search.toString();
  return query ? `/shelter/pets?${query}` : "/shelter/pets";
}

export function isEditable(status: string): boolean {
  return status === "available" || status === "reserved";
}

export const SITE_NAME = "Pet Adoption";

export function petPageTitle(name: string | null): string {
  return `${name ?? "Pet not found"} · ${SITE_NAME}`;
}
