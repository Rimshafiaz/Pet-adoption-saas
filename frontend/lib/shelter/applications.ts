import { ApiError } from "@/lib/api/request";
import type { ApplicationStatus, ShelterAdoptionApplicationRead, ShelterDecision } from "@/lib/api/types";
import { classifyRequestError } from "@/lib/shelter/requests";

export const APPLICATION_PAGE_SIZE = 20;
export const NOTES_LIMIT = 2000;
export const APPLICATION_STATUSES = ["pending", "approved", "rejected", "withdrawn"] as const;
export type ApplicationStatusFilter = ApplicationStatus | null;

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export function parseApplicationStatus(value: string | null): ApplicationStatusFilter {
  return value !== null && (APPLICATION_STATUSES as readonly string[]).includes(value)
    ? (value as ApplicationStatus)
    : null;
}

export function parsePetFilter(value: string | null): string | null {
  return value !== null && UUID.test(value) ? value.toLowerCase() : null;
}

export function applicationsHref(filter: { status?: ApplicationStatusFilter; pet?: string | null; page?: number }) {
  const search = new URLSearchParams();
  if (filter.status) search.set("status", filter.status);
  if (filter.pet) search.set("pet", filter.pet);
  if (filter.page && filter.page > 1) search.set("page", String(filter.page));
  const query = search.toString();
  return query ? `/shelter/applications?${query}` : "/shelter/applications";
}

export type Decision = "approve" | "reject" | "revoke";

export function availableDecisions(application: ShelterAdoptionApplicationRead): Decision[] {
  const { status, pet } = application;
  if (status === "pending") return pet.status === "available" ? ["approve", "reject"] : ["reject"];
  if (status === "approved" && pet.status === "reserved") return ["revoke"];
  return [];
}

export function canCompleteAdoption(application: ShelterAdoptionApplicationRead): boolean {
  return application.status === "approved" && application.pet.status === "reserved";
}

export function pendingBlockedNote(application: ShelterAdoptionApplicationRead): string | null {
  if (application.status !== "pending" || application.pet.status === "available") return null;
  return `${application.pet.name} is reserved for another applicant, so this application can’t be approved right now.`;
}

export const DECISION_COPY: Record<Decision, { action: string; confirm: string; pending: string; done: string }> = {
  approve: { action: "Approve", confirm: "Yes, approve", pending: "Approving…", done: "approved" },
  reject: { action: "Reject", confirm: "Yes, reject", pending: "Rejecting…", done: "rejected" },
  revoke: { action: "Revoke approval", confirm: "Yes, revoke", pending: "Revoking…", done: "revoked" },
};

export function decisionWarning(decision: Decision, application: ShelterAdoptionApplicationRead): string {
  const { pet, applicant } = application;
  if (decision === "approve") {
    return `Approve ${applicant.display_name}’s application? ${pet.name} will be reserved for them. Other pending applications stay open until you complete the adoption.`;
  }
  if (decision === "revoke") {
    return `Revoke the approval for ${applicant.display_name}? ${pet.name}’s reservation will be released and the pet becomes available again.`;
  }
  return `Reject ${applicant.display_name}’s application for ${pet.name}?`;
}

export function completeAdoptionWarning(petName: string): string {
  return `Mark ${petName} as adopted by the approved applicant? Any remaining pending applications for ${petName} will be rejected. This can’t be undone.`;
}

export function validateNotes(value: string): string | null {
  return value.trim().length > NOTES_LIMIT ? "Use 2,000 characters or fewer" : null;
}

export function decisionBody(notes: string, existing: string | null): ShelterDecision | undefined {
  const trimmed = notes.trim();
  if (trimmed === (existing ?? "").trim()) return undefined;
  return { shelter_notes: trimmed };
}

export type ReviewFailure =
  | { kind: "conflict"; message: string }
  | { kind: "not-found" }
  | { kind: "invalid"; message: string }
  | { kind: "signed-out" }
  | { kind: "onboarding" }
  | { kind: "message"; message: string };

export const CONFLICT_REFRESHED = "You’re now seeing the latest details.";

export function reviewFailure(error: unknown): ReviewFailure {
  if (error instanceof ApiError && error.status === 409) return { kind: "conflict", message: error.message };
  if (error instanceof ApiError && error.status === 422 && Array.isArray(error.detail)) {
    const notes = error.detail.find((issue) => issue.loc.at(-1) === "shelter_notes");
    if (notes) return { kind: "invalid", message: "Use 2,000 characters or fewer" };
  }
  return classifyRequestError(error);
}

export function refreshesView(failure: ReviewFailure): boolean {
  return failure.kind === "conflict" || failure.kind === "not-found";
}

export function failureMessage(failure: ReviewFailure, fallback: string): string {
  if (failure.kind === "conflict") return `${failure.message}. ${CONFLICT_REFRESHED}`;
  if (failure.kind === "not-found") return `That application or pet no longer exists. ${CONFLICT_REFRESHED}`;
  if (failure.kind === "invalid" || failure.kind === "message") return failure.message;
  return fallback;
}
