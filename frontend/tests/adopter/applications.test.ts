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
  type ApplicationValues,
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
  city: null,
  contact_phone: null,
  decided_at: status === "pending" ? null : "2026-12-10T10:00:00Z",
  created_at: "2026-12-09T10:00:00Z",
});

const form = (entries: Record<string, string>) => {
  const data = new FormData();
  for (const [key, value] of Object.entries(entries)) data.set(key, value);
  return data;
};

const VALID: ApplicationValues = {
  housingType: "house",
  hasGarden: "no",
  city: "Lahore",
  contactPhone: "0300 1234567",
  otherPets: "None",
  experience: "Grew up with dogs",
  message: "",
};

test("form values are read by API field name, with missing fields empty", () => {
  assert.deepEqual(applicationValuesFrom(form({ housing_type: "flat" })), {
    ...EMPTY_APPLICATION,
    housingType: "flat",
  });
  assert.deepEqual(
    applicationValuesFrom(
      form({
        housing_type: "house",
        has_garden: "yes",
        city: "Lahore",
        contact_phone: "0300 1234567",
        other_pets: "a",
        experience: "b",
        message: "c",
      }),
    ),
    {
      housingType: "house",
      hasGarden: "yes",
      city: "Lahore",
      contactPhone: "0300 1234567",
      otherPets: "a",
      experience: "b",
      message: "c",
    },
  );
});

test("a complete application passes; only the message is optional", () => {
  assert.deepEqual(validateApplication(VALID).fields, {});
  assert.deepEqual(Object.keys(validateApplication(EMPTY_APPLICATION).fields).sort(), [
    "city",
    "contact_phone",
    "experience",
    "has_garden",
    "housing_type",
    "other_pets",
  ]);
  assert.deepEqual(validateApplication({ ...VALID, otherPets: "  ", experience: " " }).fields, {
    other_pets: "This field is required",
    experience: "This field is required",
  });
});

test("housing must be a known type and the garden question is a required Yes or No", () => {
  assert.equal(validateApplication({ ...VALID, housingType: "castle" }).fields.housing_type, "Choose your type of home");
  for (const housingType of ["house", "apartment", "other"]) {
    assert.deepEqual(validateApplication({ ...VALID, housingType }).fields, {}, housingType);
  }
  for (const hasGarden of ["", "maybe"]) {
    assert.equal(validateApplication({ ...VALID, hasGarden }).fields.has_garden, "Choose Yes or No", hasGarden);
  }
});

test("city and contact phone follow the API's limits and phone format", () => {
  assert.match(validateApplication({ ...VALID, city: "x".repeat(81) }).fields.city, /80 characters/);
  assert.deepEqual(validateApplication({ ...VALID, city: "x".repeat(80) }).fields, {});
  for (const contactPhone of ["call me", "123", "0300 123456-"]) {
    assert.match(validateApplication({ ...VALID, contactPhone }).fields.contact_phone, /valid phone number/, contactPhone);
  }
  assert.match(validateApplication({ ...VALID, contactPhone: " " }).fields.contact_phone, /Enter a phone number/);
});

test("answers are limited to 2,000 characters after trimming, like the API", () => {
  const at = "x".repeat(2000);
  assert.deepEqual(validateApplication({ ...VALID, otherPets: `  ${at}  `, experience: at, message: at }).fields, {});
  const over = validateApplication({ ...VALID, otherPets: `${at}x`, experience: `${at}x`, message: `${at}x` }).fields;
  assert.deepEqual(Object.keys(over).sort(), ["experience", "message", "other_pets"]);
});

test("the request body trims answers, sends an empty message as null and maps the garden choice", () => {
  assert.deepEqual(
    buildApplication({
      housingType: "apartment",
      hasGarden: "no",
      city: " Lahore ",
      contactPhone: " 0300 1234567 ",
      otherPets: " None ",
      experience: " Two cats ",
      message: "  ",
    }),
    {
      housing_type: "apartment",
      has_garden: false,
      city: "Lahore",
      contact_phone: "0300 1234567",
      other_pets: "None",
      experience: "Two cats",
      message: null,
    },
  );
  assert.equal(buildApplication({ ...VALID, hasGarden: "yes" }).has_garden, true);
});

test("server errors on the new contact fields are shown on those fields", () => {
  const invalid = adopterFailure(
    new ApiError(422, [{ type: "string_pattern_mismatch", loc: ["body", "contact_phone"], msg: "bad" }]),
  );
  assert.ok(invalid.kind === "invalid" && invalid.errors.fields.contact_phone);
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
  assert.deepEqual([gardenLabel(null), gardenLabel(true), gardenLabel(false)], ["Not given", "Yes", "No"]);
});
