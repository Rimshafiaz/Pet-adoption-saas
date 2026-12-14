import assert from "node:assert/strict";
import { test } from "node:test";

import { ApiError } from "@/lib/api/request";
import {
  classifyRequestError,
  isEditable,
  parseShelterPage,
  parseShelterStatus,
  petPageTitle,
  shelterPetsHref,
} from "@/lib/shelter/requests";

test("request errors: 401 signs out, onboarding 403 goes to onboarding, 404 and 422 are not found", () => {
  assert.deepEqual(classifyRequestError(new ApiError(401, "Not authenticated")), { kind: "signed-out" });
  assert.deepEqual(classifyRequestError(new ApiError(403, "Onboarding required")), { kind: "onboarding" });
  assert.deepEqual(classifyRequestError(new ApiError(404, "Pet not found")), { kind: "not-found" });
  assert.deepEqual(classifyRequestError(new ApiError(422, "bad id")), { kind: "not-found" });
});

test("request errors: wrong-role 403 and 409 keep the backend message; 5xx and network are friendly", () => {
  assert.deepEqual(classifyRequestError(new ApiError(403, "Insufficient permissions")), {
    kind: "message",
    message: "Insufficient permissions",
  });
  assert.deepEqual(classifyRequestError(new ApiError(409, "Pet cannot be archived")), {
    kind: "message",
    message: "Pet cannot be archived",
  });
  assert.match((classifyRequestError(new ApiError(500, "x")) as { message: string }).message, /server had a problem/);
  assert.match((classifyRequestError(new ApiError(0, "x")) as { message: string }).message, /reach the server/);
  assert.equal(classifyRequestError(new TypeError("x")).kind, "message");
});

test("status and page parameters: unknown values fall back safely", () => {
  assert.equal(parseShelterStatus("archived"), "archived");
  assert.equal(parseShelterStatus("deleted"), null);
  assert.equal(parseShelterStatus(null), null);
  assert.equal(parseShelterPage("3"), 3);
  for (const bad of [null, "0", "-1", "2.5", "abc", "999999"]) {
    assert.equal(parseShelterPage(bad), 1, String(bad));
  }
});

test("list links omit defaults", () => {
  assert.equal(shelterPetsHref(null), "/shelter/pets");
  assert.equal(shelterPetsHref("reserved"), "/shelter/pets?status=reserved");
  assert.equal(shelterPetsHref("adopted", 2), "/shelter/pets?status=adopted&page=2");
  assert.equal(shelterPetsHref(null, 1), "/shelter/pets");
});

test("only available and reserved pets are editable", () => {
  assert.equal(isEditable("available"), true);
  assert.equal(isEditable("reserved"), true);
  assert.equal(isEditable("adopted"), false);
  assert.equal(isEditable("archived"), false);
});

test("manage page title uses the pet's name, or says the pet wasn't found", () => {
  assert.equal(petPageTitle("Biscuit"), "Biscuit · Pet Adoption");
  assert.equal(petPageTitle(null), "Pet not found · Pet Adoption");
});
