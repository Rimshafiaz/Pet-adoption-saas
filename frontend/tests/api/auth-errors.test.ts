import assert from "node:assert/strict";
import { test } from "node:test";

import { ONBOARDING_REQUIRED, isUnauthenticated, needsOnboarding } from "@/lib/api/auth-errors";
import { ApiError } from "@/lib/api/request";

test("401 is unauthenticated, whatever the backend's detail", () => {
  for (const detail of ["Not authenticated", "Invalid or expired token", null]) {
    const error = new ApiError(401, detail);
    assert.equal(isUnauthenticated(error), true, String(detail));
    assert.equal(needsOnboarding(error), false, String(detail));
  }
});

test("403 'Onboarding required' needs onboarding and is not unauthenticated", () => {
  const error = new ApiError(403, ONBOARDING_REQUIRED);
  assert.equal(ONBOARDING_REQUIRED, "Onboarding required");
  assert.equal(needsOnboarding(error), true);
  assert.equal(isUnauthenticated(error), false);
});

test("other 403 responses are neither", () => {
  for (const detail of ["Insufficient permissions", "onboarding required", null]) {
    const error = new ApiError(403, detail);
    assert.equal(needsOnboarding(error), false, String(detail));
    assert.equal(isUnauthenticated(error), false, String(detail));
  }
});

test("network, server and not-found errors are neither", () => {
  for (const error of [new ApiError(0, null), new ApiError(500, null), new ApiError(404, "Pet not found")]) {
    assert.equal(isUnauthenticated(error), false, error.message);
    assert.equal(needsOnboarding(error), false, error.message);
  }
});

test("values that are not ApiError are neither, even if they look like one", () => {
  const lookalikes: unknown[] = [
    new Error("401"),
    { status: 401, detail: "Not authenticated" },
    { status: 403, detail: ONBOARDING_REQUIRED },
    "Onboarding required",
    401,
    null,
    undefined,
  ];
  for (const value of lookalikes) {
    assert.equal(isUnauthenticated(value), false, String(value));
    assert.equal(needsOnboarding(value), false, String(value));
  }
});
