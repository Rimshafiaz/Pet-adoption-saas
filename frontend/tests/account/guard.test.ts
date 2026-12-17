import assert from "node:assert/strict";
import { test } from "node:test";

import { accountStateFromError, destinationAfterSignIn, guardDecision, type AccountState } from "@/lib/account/guard";
import { ApiError } from "@/lib/api/request";
import type { UserRead, UserRole } from "@/lib/api/types";

const user = (role: UserRole): UserRead => ({
  id: "u1",
  email: "person@example.com",
  display_name: "Person",
  role,
  created_at: "2026-12-13T00:00:00Z",
  shelter: role === "shelter" ? { city: "Lahore", address: null, phone: null, contact_email: null, description: null } : null,
});
const ready = (role: UserRole): AccountState => ({ status: "ready", user: user(role) });

test("errors from GET /me map to account states", () => {
  assert.deepEqual(accountStateFromError(new ApiError(401, "Not authenticated")), { status: "signed-out" });
  assert.deepEqual(accountStateFromError(new ApiError(403, "Onboarding required")), { status: "needs-onboarding" });
  assert.deepEqual(accountStateFromError(new ApiError(403, "Insufficient permissions")), {
    status: "error",
    message: "Insufficient permissions",
  });
  assert.deepEqual(accountStateFromError(new ApiError(0, null, "Could not reach the server")), {
    status: "error",
    message: "Could not reach the server",
  });
  assert.equal(accountStateFromError(new Error("x")).status, "error");
});

test("loading waits and errors are shown, on every kind of page", () => {
  for (const kind of ["account", "onboarding"] as const) {
    assert.deepEqual(guardDecision({ status: "loading" }, { pathname: "/me", kind }), { action: "wait" });
    assert.deepEqual(guardDecision({ status: "error", message: "down" }, { pathname: "/me", kind }), {
      action: "error",
      message: "down",
    });
  }
});

test("signed-out users go to login and come back to the same page", () => {
  assert.deepEqual(guardDecision({ status: "signed-out" }, { pathname: "/shelter", kind: "account" }), {
    action: "redirect",
    to: "/login?next=%2Fshelter",
  });
  assert.deepEqual(guardDecision({ status: "signed-out" }, { pathname: "/onboarding", kind: "onboarding" }), {
    action: "redirect",
    to: "/login?next=%2Fonboarding",
  });
});

test("users without a profile are sent to onboarding, which they can see", () => {
  assert.deepEqual(guardDecision({ status: "needs-onboarding" }, { pathname: "/me", kind: "account" }), {
    action: "redirect",
    to: "/onboarding",
  });
  assert.deepEqual(guardDecision({ status: "needs-onboarding" }, { pathname: "/shelter", kind: "account" }), {
    action: "redirect",
    to: "/onboarding",
  });
  assert.deepEqual(guardDecision({ status: "needs-onboarding" }, { pathname: "/onboarding", kind: "onboarding" }), {
    action: "render",
  });
});

test("onboarded users leave the onboarding page for their own home", () => {
  assert.deepEqual(guardDecision(ready("adopter"), { pathname: "/onboarding", kind: "onboarding" }), {
    action: "redirect",
    to: "/pets",
  });
  assert.deepEqual(guardDecision(ready("shelter"), { pathname: "/onboarding", kind: "onboarding" }), {
    action: "redirect",
    to: "/shelter",
  });
});

test("the wrong role is sent to its own home; the right role and shared pages render", () => {
  assert.deepEqual(guardDecision(ready("adopter"), { pathname: "/shelter", kind: "account" }), {
    action: "redirect",
    to: "/pets",
  });
  assert.deepEqual(guardDecision(ready("adopter"), { pathname: "/shelter/pets", kind: "account" }), {
    action: "redirect",
    to: "/pets",
  });
  assert.deepEqual(guardDecision(ready("shelter"), { pathname: "/shelter", kind: "account" }), { action: "render" });
  assert.deepEqual(guardDecision(ready("shelter"), { pathname: "/me", kind: "account" }), { action: "render" });
  assert.deepEqual(guardDecision(ready("adopter"), { pathname: "/me", kind: "account" }), { action: "render" });
});

test("an explicit page role overrides the path rule", () => {
  assert.deepEqual(guardDecision(ready("shelter"), { pathname: "/me/favourites", kind: "account", role: "adopter" }), {
    action: "redirect",
    to: "/shelter",
  });
});

test("after signing in, users go to a safe next page or their role's home", () => {
  assert.equal(destinationAfterSignIn(ready("adopter"), null), "/pets");
  assert.equal(destinationAfterSignIn(ready("shelter"), null), "/shelter");
  assert.equal(destinationAfterSignIn(ready("adopter"), "/pets?species=dog"), "/pets?species=dog");
  assert.equal(destinationAfterSignIn(ready("shelter"), "/shelter/pets"), "/shelter/pets");
});

test("after signing in, shelters land on their dashboard unless the destination is a shelter page", () => {
  for (const next of ["/me", "/", "/pets", "/pets/abc", "/me/favourites"]) {
    assert.equal(destinationAfterSignIn(ready("shelter"), next), "/shelter", next);
  }
  assert.equal(destinationAfterSignIn(ready("shelter"), "/shelter"), "/shelter");
  assert.equal(destinationAfterSignIn(ready("shelter"), "/shelter/applications?status=pending"), "/shelter/applications?status=pending");
  assert.equal(destinationAfterSignIn(ready("shelter"), "/shelterx"), "/shelter");
  assert.equal(destinationAfterSignIn(ready("adopter"), "/me"), "/me");
  assert.equal(destinationAfterSignIn(ready("adopter"), "/"), "/pets");
  assert.equal(destinationAfterSignIn(ready("shelter"), "/"), "/shelter");
  assert.equal(destinationAfterSignIn(ready("adopter"), "/pets/abc/apply"), "/pets/abc/apply");
  assert.equal(destinationAfterSignIn(ready("adopter"), "/pets/abc"), "/pets/abc");
});

test("after signing in, unsafe, wrong-role and onboarding destinations fall back to home", () => {
  for (const next of ["//evil.example", "https://evil.example", "/\\evil"]) {
    assert.equal(destinationAfterSignIn(ready("shelter"), next), "/shelter", next);
  }
  assert.equal(destinationAfterSignIn(ready("adopter"), "/shelter"), "/pets");
  assert.equal(destinationAfterSignIn(ready("adopter"), "/onboarding"), "/pets");
});

test("after signing in without a profile, users go to onboarding whatever next says", () => {
  assert.equal(destinationAfterSignIn({ status: "needs-onboarding" }, "/shelter"), "/onboarding");
  assert.equal(destinationAfterSignIn({ status: "needs-onboarding" }, null), "/onboarding");
});

test("there is no destination while loading, signed out or failed", () => {
  assert.equal(destinationAfterSignIn({ status: "loading" }, "/me"), null);
  assert.equal(destinationAfterSignIn({ status: "signed-out" }, "/me"), null);
  assert.equal(destinationAfterSignIn({ status: "error", message: "x" }, "/me"), null);
});

test("adopter pages send shelters home and signed-out visitors to login with the page as return path", () => {
  for (const pathname of ["/me/applications", "/me/favourites", "/me/adopted", "/pets/p1/apply"]) {
    assert.deepEqual(guardDecision(ready("adopter"), { pathname, kind: "account" }), { action: "render" }, pathname);
    assert.deepEqual(guardDecision(ready("shelter"), { pathname, kind: "account" }), {
      action: "redirect",
      to: "/shelter",
    });
    assert.deepEqual(guardDecision({ status: "signed-out" }, { pathname, kind: "account" }), {
      action: "redirect",
      to: `/login?next=${encodeURIComponent(pathname)}`,
    });
  }
  assert.deepEqual(guardDecision(ready("shelter"), { pathname: "/me", kind: "account" }), { action: "render" });
});
