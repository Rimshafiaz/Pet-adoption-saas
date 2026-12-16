import assert from "node:assert/strict";
import { test } from "node:test";

import {
  ALREADY_ONBOARDED,
  EMAIL_ALREADY_REGISTERED,
  LIMITS,
  buildOnboardingRequest,
  classifyOnboardingError,
  onboardingFormFrom,
  validateOnboardingForm,
  type OnboardingForm,
} from "@/lib/account/onboarding";
import { ApiError } from "@/lib/api/request";

const SHELTER = { role: "shelter", displayName: "Paws", city: "Lahore", address: "12 Canal Road", phone: "0300 1234567", contactEmail: "hi@paws.example" };

const form = (overrides: Partial<OnboardingForm> = {}): OnboardingForm => ({
  role: "adopter",
  displayName: "Ayesha",
  city: "",
  address: "",
  phone: "",
  contactEmail: "",
  description: "",
  ...overrides,
});

test("an adopter request has only name and role, even if shelter fields were typed", () => {
  assert.deepEqual(buildOnboardingRequest(form({ displayName: "  Ayesha  ", city: "Lahore", phone: "123" })), {
    display_name: "Ayesha",
    role: "adopter",
  });
});

test("a shelter request trims values and omits an empty description", () => {
  assert.deepEqual(
    buildOnboardingRequest(
      form({ ...SHELTER, displayName: " Paws ", city: " Lahore ", address: " 12 Canal Road ", phone: " 0300 1234567 ", contactEmail: " hi@paws.example ", description: "  " }),
    ),
    {
      display_name: "Paws",
      role: "shelter",
      shelter: { city: "Lahore", address: "12 Canal Road", phone: "0300 1234567", contact_email: "hi@paws.example" },
    },
  );
});

test("a shelter request keeps a filled description", () => {
  assert.deepEqual(buildOnboardingRequest(form({ ...SHELTER, description: " Open daily " })).shelter?.description, "Open daily");
});

test("the request never contains fields the backend forbids", () => {
  for (const role of ["adopter", "shelter"]) {
    const body = buildOnboardingRequest(form({ ...SHELTER, role }));
    assert.deepEqual(Object.keys(body).sort(), role === "adopter" ? ["display_name", "role"] : ["display_name", "role", "shelter"]);
    for (const banned of ["email", "id", "shelter_id", "status", "created_at"]) assert.equal(banned in body, false);
  }
});

test("an unknown role is rejected rather than sent", () => {
  assert.throws(() => buildOnboardingRequest(form({ role: "admin" })), /Invalid account type/);
  assert.equal(validateOnboardingForm(form({ role: "" })).fields.role, "Choose an account type");
  assert.equal(validateOnboardingForm(form({ role: "admin" })).fields.role, "Choose an account type");
});

test("client validation uses the same keys as the backend's errors", () => {
  assert.deepEqual(validateOnboardingForm(form({ role: "shelter", displayName: "   ", city: " " })).fields, {
    display_name: "This field is required",
    "shelter.city": "This field is required",
    "shelter.address": "This field is required",
    "shelter.phone": "This field is required",
    "shelter.contact_email": "This field is required",
  });
  assert.deepEqual(validateOnboardingForm(form(SHELTER)).fields, {});
  assert.deepEqual(validateOnboardingForm(form()).fields, {});
  assert.deepEqual(validateOnboardingForm(form({ city: "" })).fields, {}, "adopters need no city");
});

test("client validation enforces the backend's length limits after trimming", () => {
  const long = (n: number) => "x".repeat(n);
  const errors = validateOnboardingForm(
    form({
      ...SHELTER,
      displayName: long(LIMITS.displayName + 1),
      city: long(LIMITS.city + 1),
      address: long(LIMITS.address + 1),
      phone: "1".repeat(LIMITS.phone + 1),
      description: long(LIMITS.description + 1),
    }),
  ).fields;
  assert.deepEqual(Object.keys(errors).sort(), [
    "display_name",
    "shelter.address",
    "shelter.city",
    "shelter.description",
    "shelter.phone",
  ]);
  assert.deepEqual(
    validateOnboardingForm(
      form({ ...SHELTER, displayName: ` ${long(LIMITS.displayName)} `, city: long(LIMITS.city), address: long(LIMITS.address), phone: "1".repeat(LIMITS.phone) }),
    ).fields,
    {},
  );
});

test("form values are read from FormData, with missing or file entries treated as empty", () => {
  const data = new FormData();
  data.set("role", "shelter");
  data.set("display_name", "Paws");
  data.set("city", new Blob(["x"]));
  assert.deepEqual(onboardingFormFrom(data), {
    role: "shelter",
    displayName: "Paws",
    city: "",
    address: "",
    phone: "",
    contactEmail: "",
    description: "",
  });
});

test("onboarding failures are classified for the form", () => {
  assert.deepEqual(classifyOnboardingError(new ApiError(409, ALREADY_ONBOARDED)), { kind: "already-onboarded" });
  assert.deepEqual(classifyOnboardingError(new ApiError(401, "Invalid or expired token")), { kind: "signed-out" });
  const duplicate = classifyOnboardingError(new ApiError(409, EMAIL_ALREADY_REGISTERED));
  assert.equal(duplicate.kind, "error");
  assert.match(duplicate.kind === "error" ? duplicate.message : "", /already linked to another profile/);
  assert.deepEqual(classifyOnboardingError(new ApiError(422, [{ loc: ["body", "display_name"], msg: "Field required", type: "missing" }])), {
    kind: "invalid",
    errors: { fields: { display_name: "This field is required" }, form: [] },
  });
  assert.deepEqual(classifyOnboardingError(new ApiError(400, "An email address is required")), {
    kind: "error",
    message: "An email address is required",
  });
  assert.deepEqual(classifyOnboardingError(new ApiError(0, null, "Could not reach the server")), {
    kind: "error",
    message: "Could not reach the server",
  });
  assert.equal(classifyOnboardingError(new Error("boom")).kind, "error");
});
