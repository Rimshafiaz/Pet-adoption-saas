import assert from "node:assert/strict";
import { test } from "node:test";

import { ApiError } from "@/lib/api/request";
import type { ApplicationStatus, PetStatus, ShelterAdoptionApplicationRead } from "@/lib/api/types";
import {
  applicationsHref,
  availableDecisions,
  canCompleteAdoption,
  completeAdoptionWarning,
  decisionBody,
  decisionWarning,
  failureMessage,
  refreshesView,
  parseApplicationStatus,
  parsePetFilter,
  pendingBlockedNote,
  reviewFailure,
  validateNotes,
} from "@/lib/shelter/applications";

const PET = "3f2c1e9a-0b1d-4c55-9a8e-1234567890ab";

const application = (status: ApplicationStatus, petStatus: PetStatus, notes: string | null = null) =>
  ({
    id: "a1",
    pet: { id: PET, name: "Biscuit", species: "dog", status: petStatus },
    status,
    housing_type: "house",
    has_garden: null,
    other_pets: null,
    experience: null,
    message: null,
    city: null,
    contact_phone: null,
    decided_at: status === "pending" ? null : "2026-12-10T10:00:00Z",
    created_at: "2026-12-09T10:00:00Z",
    applicant: { id: "u1", display_name: "Amna", email: "amna@example.com" },
    shelter_notes: notes,
  }) satisfies ShelterAdoptionApplicationRead;

test("status and pet filters accept only known statuses and UUIDs", () => {
  for (const value of ["pending", "approved", "rejected", "withdrawn"])
    assert.equal(parseApplicationStatus(value), value);
  for (const value of [null, "", "adopted", "PENDING", "all"]) assert.equal(parseApplicationStatus(value), null);
  assert.equal(parsePetFilter(PET.toUpperCase()), PET);
  for (const value of [null, "", "p1", `${PET}x`, "../shelter"]) assert.equal(parsePetFilter(value), null);
});

test("review links keep filters and drop defaults", () => {
  assert.equal(applicationsHref({}), "/shelter/applications");
  assert.equal(applicationsHref({ page: 1 }), "/shelter/applications");
  assert.equal(
    applicationsHref({ status: "approved", pet: PET, page: 3 }),
    `/shelter/applications?status=approved&pet=${PET}&page=3`,
  );
  assert.equal(applicationsHref({ pet: PET }), `/shelter/applications?pet=${PET}`);
});

test("actions follow the backend workflow for each application and pet status", () => {
  assert.deepEqual(availableDecisions(application("pending", "available")), ["approve", "reject"]);
  assert.deepEqual(availableDecisions(application("pending", "reserved")), ["reject"]);
  assert.deepEqual(availableDecisions(application("approved", "reserved")), ["revoke"]);
  for (const [status, pet] of [
    ["approved", "adopted"],
    ["rejected", "available"],
    ["withdrawn", "available"],
    ["rejected", "archived"],
  ] as const) {
    assert.deepEqual(availableDecisions(application(status, pet)), [], `${status}/${pet}`);
    assert.equal(canCompleteAdoption(application(status, pet)), false, `${status}/${pet}`);
  }
  assert.equal(canCompleteAdoption(application("approved", "reserved")), true);
  assert.equal(canCompleteAdoption(application("pending", "reserved")), false);
  assert.match(pendingBlockedNote(application("pending", "reserved")) ?? "", /reserved for another applicant/);
  assert.equal(pendingBlockedNote(application("pending", "available")), null);
  assert.equal(pendingBlockedNote(application("approved", "reserved")), null);
});

test("confirmations explain reservations, releases and what completing an adoption does", () => {
  assert.match(
    decisionWarning("approve", application("pending", "available")),
    /will be reserved.*Other pending applications stay open/,
  );
  assert.match(decisionWarning("revoke", application("approved", "reserved")), /reservation will be released/);
  assert.match(decisionWarning("reject", application("pending", "available")), /Reject Amna’s application for Biscuit/);
  const complete = completeAdoptionWarning("Biscuit");
  assert.match(complete, /Mark Biscuit as adopted/);
  assert.match(complete, /remaining pending applications for Biscuit will be rejected/);
});

test("notes: limited to 2,000 characters after trimming; only sent when they change", () => {
  assert.equal(validateNotes(`  ${"x".repeat(2000)}  `), null);
  assert.equal(validateNotes("x".repeat(2001)), "Use 2,000 characters or fewer");
  assert.equal(decisionBody("", null), undefined);
  assert.equal(decisionBody("   ", null), undefined);
  assert.equal(decisionBody(" Kept ", "Kept"), undefined);
  assert.deepEqual(decisionBody("  Great fit  ", null), { shelter_notes: "Great fit" });
  assert.deepEqual(decisionBody("New", "Old"), { shelter_notes: "New" });
  assert.deepEqual(decisionBody("", "Old"), { shelter_notes: "" });
});

test("failures: 409 conflicts keep the server reason, notes 422 is a field error, others are classified", () => {
  const conflict = reviewFailure(new ApiError(409, "This pet is not available for adoption"));
  assert.deepEqual(conflict, { kind: "conflict", message: "This pet is not available for adoption" });
  assert.equal(
    failureMessage(conflict, "x"),
    "This pet is not available for adoption. You’re now seeing the latest details.",
  );
  const invalid = reviewFailure(
    new ApiError(422, [{ type: "string_too_long", loc: ["body", "shelter_notes"], msg: "too long" }]),
  );
  assert.deepEqual(invalid, { kind: "invalid", message: "Use 2,000 characters or fewer" });
  assert.equal(reviewFailure(new ApiError(404, "Application not found")).kind, "not-found");
  assert.match(failureMessage({ kind: "not-found" }, "x"), /no longer exists/);
  assert.equal(reviewFailure(new ApiError(401, "Not authenticated")).kind, "signed-out");
  assert.equal(reviewFailure(new ApiError(403, "Onboarding required")).kind, "onboarding");
  assert.equal(failureMessage({ kind: "signed-out" }, "Fallback"), "Fallback");
  assert.equal(reviewFailure(new ApiError(0, null, "down")).kind, "message");
  assert.equal(refreshesView(conflict), true);
  assert.equal(refreshesView({ kind: "not-found" }), true);
  assert.equal(refreshesView(invalid), false);
  assert.equal(refreshesView({ kind: "message", message: "down" }), false);
});
