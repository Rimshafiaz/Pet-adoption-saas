import assert from "node:assert/strict";
import { test } from "node:test";

import {
  buildShelterProfileUpdate,
  mapsUrl,
  shelterProfileFormFrom,
  shelterProfileIncomplete,
  telHref,
  validEmail,
  validPhone,
  validateShelterContact,
  validateShelterProfile,
} from "@/lib/account/shelter-profile";
import { emptyFormErrors } from "@/lib/api/validation";

const FORM = { city: "Lahore", address: "12 Canal Road", phone: "+92 300 1234567", contactEmail: "hi@paws.example", description: "" };

test("phone numbers follow the backend's pattern", () => {
  for (const phone of ["0300 1234567", "+92 300 1234567", "042-35761234", "1234567", " 0300 1234567 "]) {
    assert.equal(validPhone(phone), true, phone);
  }
  for (const phone of ["", "123", "phone me", "+92 300 12345678901234567", "0300 123456-", "+-1234567"]) {
    assert.equal(validPhone(phone), false, phone);
  }
});

test("contact emails need one @ and a dotted domain", () => {
  for (const email of ["hi@paws.example", "a.b+c@d.co"]) assert.equal(validEmail(email), true, email);
  for (const email of ["", "plain", "a@b", "a b@c.d", "@c.d", "a@@b.c"]) assert.equal(validEmail(email), false, email);
});

test("every contact field is required and keys use the given prefix", () => {
  const errors = emptyFormErrors();
  validateShelterContact(errors, { city: "", address: " ", phone: "", contactEmail: "", description: "" }, "shelter.");
  assert.deepEqual(Object.keys(errors.fields).sort(), ["shelter.address", "shelter.city", "shelter.contact_email", "shelter.phone"]);
});

test("format errors are reported on the matching field", () => {
  const errors = emptyFormErrors();
  validateShelterContact(errors, { ...FORM, phone: "call me", contactEmail: "nope" });
  assert.match(errors.fields.phone, /valid phone number/);
  assert.equal(errors.fields.contact_email, "Enter a valid email address");
  const clean = emptyFormErrors();
  validateShelterContact(clean, FORM);
  assert.deepEqual(clean.fields, {});
});

test("map and phone links are built safely", () => {
  assert.equal(
    mapsUrl("12 Canal Road & Co", "Lahore"),
    "https://www.google.com/maps/search/?api=1&query=12%20Canal%20Road%20%26%20Co%2C%20Lahore",
  );
  assert.equal(telHref("+92 300-123 4567"), "tel:+923001234567");
});

const PROFILE = { displayName: " Paws ", ...FORM, description: "  " };

test("the update request is trimmed, sends every field and clears an empty description", () => {
  assert.deepEqual(buildShelterProfileUpdate({ ...PROFILE, city: " Lahore ", contactEmail: " hi@paws.example " }), {
    display_name: "Paws",
    city: "Lahore",
    address: "12 Canal Road",
    phone: "+92 300 1234567",
    contact_email: "hi@paws.example",
    description: null,
  });
  assert.equal(buildShelterProfileUpdate({ ...PROFILE, description: " Open daily " }).description, "Open daily");
});

test("the update request never contains account fields", () => {
  const body = buildShelterProfileUpdate(PROFILE);
  for (const banned of ["email", "id", "role", "user_id", "shelter_id"]) assert.equal(banned in body, false);
});

test("profile validation needs a name plus every contact field, with backend keys", () => {
  const errors = validateShelterProfile({ displayName: " ", city: "", address: "", phone: "", contactEmail: "", description: "" });
  assert.deepEqual(Object.keys(errors.fields).sort(), ["address", "city", "contact_email", "display_name", "phone"]);
  assert.deepEqual(validateShelterProfile(PROFILE).fields, {});
  assert.match(validateShelterProfile({ ...PROFILE, displayName: "x".repeat(121) }).fields.display_name, /120/);
});

test("form values are read from FormData", () => {
  const data = new FormData();
  data.set("display_name", "Paws");
  data.set("contact_email", "hi@paws.example");
  assert.deepEqual(shelterProfileFormFrom(data), {
    displayName: "Paws",
    city: "",
    address: "",
    phone: "",
    contactEmail: "hi@paws.example",
    description: "",
  });
});

test("a shelter profile is incomplete until address, phone and contact email are set", () => {
  const full = { city: "Lahore", address: "12 Canal Road", phone: "0300 1234567", contact_email: "hi@paws.example", description: null };
  assert.equal(shelterProfileIncomplete(full), false);
  for (const key of ["address", "phone", "contact_email"] as const) {
    assert.equal(shelterProfileIncomplete({ ...full, [key]: null }), true, key);
  }
  assert.equal(shelterProfileIncomplete(null), false);
});
