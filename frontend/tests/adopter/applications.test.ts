import assert from "node:assert/strict";
import { test } from "node:test";

import {
  adopterFailure,
  applicationValuesFrom,
  buildApplication,
  canWithdraw,
  EMPTY_APPLICATION,
  gardenLabel,
  openApplicationFor,
  statusNote,
  validateApplication,
  withdrawWarning,
} from "@/lib/adopter/applications";
import { ApiError } from "@/lib/api/request";
import type { AdoptionApplicationRead, ApplicationStatus, PetStatus } from "@/lib/api/types";

const application = (
  status: ApplicationStatus,
  petStatus: PetStatus = "available",
  petId = "p1",
): AdoptionApplicationRead => ({
  id: `a-${status}-${petId}`,
  pet: { id: petId, name: "Biscuit", species: "dog", status: petStatus },
  status,
  housing_type: "house",
  has_garden: null,
  other_pets: null,
  experience: null,
  message: null,
  decided_at: status === "pending" ? null : "2026-12-10T10:00:00Z",
  created_at: "2026-12-09T10:00:00Z",
});

const form = (entries: Record<string, string>) => {
  const data = new FormData();
  for (const [key, value] of Object.entries(entries)) data.set(key, value);
  return data;
};

test("form values are read by API field name, with missing fields empty", () => {
  assert.deepEqual(applicationValuesFrom(form({ housing_type: "flat" })), {
    ...EMPTY_APPLICATION,
    housingType: "flat",
  });
  assert.deepEqual(
    applicationValuesFrom(
      form({ housing_type: "house", has_garden: "yes", other_pets: "a", experience: "b", message: "c" }),
    ),
    { housingType: "house", hasGarden: "yes", otherPets: "a", experience: "b", message: "c" },
  );
});

test("housing is required and must be a known type; garden must be yes, no or not specified", () => {
  assert.equal(validateApplication(EMPTY_APPLICATION).fields.housing_type, "Choose your type of home");
  assert.equal(
    validateApplication({ ...EMPTY_APPLICATION, housingType: "castle" }).fields.housing_type,
    "Choose your type of home",
  );
  for (const housingType of ["house", "apartment", "other"]) {
    assert.deepEqual(validateApplication({ ...EMPTY_APPLICATION, housingType }).fields, {}, housingType);
  }
  assert.equal(
    validateApplication({ ...EMPTY_APPLICATION, housingType: "house", hasGarden: "maybe" }).fields.has_garden,
    "Choose an option",
  );
});

test("answers are limited to 2,000 characters after trimming, like the API", () => {
  const base = { ...EMPTY_APPLICATION, housingType: "house" };
  const at = "x".repeat(2000);
  assert.deepEqual(validateApplication({ ...base, otherPets: `  ${at}  `, experience: at, message: at }).fields, {});
  const over = validateApplication({ ...base, otherPets: `${at}x`, experience: `${at}x`, message: `${at}x` }).fields;
  assert.deepEqual(Object.keys(over).sort(), ["experience", "message", "other_pets"]);
});

test("the request body trims answers, sends empty answers as null and maps the garden choice", () => {
  assert.deepEqual(
    buildApplication({
      housingType: "apartment",
      hasGarden: "",
      otherPets: "  ",
      experience: " Two cats ",
      message: "",
    }),
    { housing_type: "apartment", has_garden: null, other_pets: null, experience: "Two cats", message: null },
  );
  assert.equal(buildApplication({ ...EMPTY_APPLICATION, housingType: "house", hasGarden: "yes" }).has_garden, true);
  assert.equal(buildApplication({ ...EMPTY_APPLICATION, housingType: "house", hasGarden: "no" }).has_garden, false);
});

test("failures are classified: field 422s, 409 conflicts, 404, auth and plain messages", () => {
  const invalid = adopterFailure(
    new ApiError(422, [
      { type: "string_too_long", loc: ["body", "message"], msg: "String should have at most 2000 characters" },
    ]),
  );
  assert.equal(invalid.kind, "invalid");
  assert.ok(invalid.kind === "invalid" && invalid.errors.fields.message);
  assert.deepEqual(adopterFailure(new ApiError(409, "You already have a pending application for this pet")), {
    kind: "conflict",
    message: "You already have a pending application for this pet",
  });
  assert.deepEqual(adopterFailure(new ApiError(409, "Pet is not available"), "Custom"), {
    kind: "conflict",
    message: "Custom",
  });
  assert.equal(adopterFailure(new ApiError(404, "Pet not found")).kind, "not-found");
  assert.equal(
    adopterFailure(new ApiError(422, [{ type: "uuid_parsing", loc: ["path", "pet_id"], msg: "bad" }])).kind,
    "not-found",
  );
  assert.equal(adopterFailure(new ApiError(401, "Not authenticated")).kind, "signed-out");
  assert.equal(adopterFailure(new ApiError(403, "Onboarding required")).kind, "onboarding");
  assert.equal(adopterFailure(new ApiError(0, null, "Could not reach the server")).kind, "message");
  assert.deepEqual(adopterFailure(new ApiError(400, "Bad request")), { kind: "message", message: "Bad request" });
});

test("an open application is the pending or approved one for this pet only", () => {
  const list = [application("withdrawn"), application("rejected"), application("pending", "available", "p2")];
  assert.equal(openApplicationFor(list, "p1"), null);
  const pending = application("pending");
  assert.equal(openApplicationFor([...list, pending], "p1"), pending);
  const approved = application("approved", "reserved");
  assert.equal(openApplicationFor([approved], "p1"), approved);
});

test("only pending applications, or approved ones before the adoption completes, can be withdrawn", () => {
  assert.equal(canWithdraw(application("pending")), true);
  assert.equal(canWithdraw(application("approved", "reserved")), true);
  assert.equal(canWithdraw(application("approved", "adopted")), false);
  assert.equal(canWithdraw(application("rejected")), false);
  assert.equal(canWithdraw(application("withdrawn")), false);
});

test("withdrawing an approved application warns that the reservation is released", () => {
  assert.match(withdrawWarning(application("approved", "reserved")), /reservation will be released/);
  assert.doesNotMatch(withdrawWarning(application("pending")), /reservation/);
});

test("status notes describe each stage, including a completed adoption", () => {
  assert.match(statusNote(application("pending")), /reviewing/);
  assert.match(statusNote(application("approved", "reserved")), /reserved Biscuit/);
  assert.match(statusNote(application("approved", "adopted")), /Adoption complete/);
  assert.match(statusNote(application("rejected")), /didn’t go ahead/);
  assert.match(statusNote(application("withdrawn")), /withdrew/);
  assert.deepEqual([gardenLabel(null), gardenLabel(true), gardenLabel(false)], ["Not specified", "Yes", "No"]);
});
