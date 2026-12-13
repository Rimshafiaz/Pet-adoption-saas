import assert from "node:assert/strict";
import { test } from "node:test";

import { ApiError } from "@/lib/api/request";
import { hasFormErrors, validationErrors } from "@/lib/api/validation";

const issue = (loc: (string | number)[], msg: string, type?: string) => ({ loc, msg, type });

test("field errors are keyed by their path without the leading body segment", () => {
  const error = new ApiError(422, [
    issue(["body", "shelter", "city"], "String should have at least 1 character", "string_too_short"),
    issue(["body", "shelter", "phone"], "String should have at most 30 characters", "string_too_long"),
  ]);
  assert.deepEqual(validationErrors(error), {
    fields: { "shelter.city": "This field is required", "shelter.phone": "String should have at most 30 characters" },
    form: [],
  });
});

test("whole-body errors become form errors without Pydantic's 'Value error,' prefix", () => {
  const error = new ApiError(422, [
    issue(["body"], "Value error, Shelter details are required for shelter accounts", "value_error"),
  ]);
  assert.deepEqual(validationErrors(error), { fields: {}, form: ["Shelter details are required for shelter accounts"] });
});

test("missing fields read as required", () => {
  const error = new ApiError(422, [issue(["body", "display_name"], "Field required", "missing")]);
  assert.equal(validationErrors(error)?.fields.display_name, "This field is required");
});

test("only the first error per field is kept and duplicate form errors are merged", () => {
  const error = new ApiError(422, [
    issue(["body", "display_name"], "first"),
    issue(["body", "display_name"], "second"),
    issue(["body"], "same"),
    issue(["body"], "same"),
  ]);
  assert.deepEqual(validationErrors(error), { fields: { display_name: "first" }, form: ["same"] });
});

test("a backend FieldValidationError (value_error on one field) maps to that field", () => {
  const error = new ApiError(422, [issue(["body", "next_due_on"], "Must be on or after the given date", "value_error")]);
  assert.deepEqual(validationErrors(error)?.fields, { next_due_on: "Must be on or after the given date" });
});

test("a short minimum-length message that is not about required fields is kept as is", () => {
  const error = new ApiError(422, [issue(["body", "x"], "String should have at least 3 characters", "string_too_short")]);
  assert.equal(validationErrors(error)?.fields.x, "String should have at least 3 characters");
});

test("non-422 errors, string details and non-ApiError values are not validation errors", () => {
  assert.equal(validationErrors(new ApiError(409, "User is already onboarded")), null);
  assert.equal(validationErrors(new ApiError(422, "Unprocessable")), null);
  assert.equal(validationErrors(new ApiError(400, [issue(["body", "a"], "x")])), null);
  assert.equal(validationErrors(new Error("boom")), null);
  assert.equal(validationErrors(null), null);
});

test("hasFormErrors is true only when something is reported", () => {
  assert.equal(hasFormErrors({ fields: {}, form: [] }), false);
  assert.equal(hasFormErrors({ fields: { a: "x" }, form: [] }), true);
  assert.equal(hasFormErrors({ fields: {}, form: ["x"] }), true);
});
